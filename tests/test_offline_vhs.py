"""Offline startup, functional, and OOM-guard verification suite for comfyui-videohelpersuite-offline."""

import asyncio
import importlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import torch
from PIL import Image


def _ensure_comfy_root():
    for candidate in ("/app/ComfyUI", os.environ.get("COMFYUI_ROOT", "")):
        if candidate and os.path.isdir(candidate) and candidate not in sys.path:
            sys.path.insert(0, candidate)
    if not torch.cuda.is_available():
        from comfy import cli_args
        cli_args.args.cpu = True


class TestOfflineVHS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _ensure_comfy_root()
        cls.pkg_dir = Path(__file__).resolve().parent.parent
        cls.parent_dir = str(cls.pkg_dir.parent)
        cls.pkg_name = cls.pkg_dir.name
        if cls.parent_dir not in sys.path:
            sys.path.insert(0, cls.parent_dir)

        # Pre-import ComfyUI core modules (as ComfyUI does before loading custom nodes)
        import comfy_api.v0_0_2  # noqa: F401
        import folder_paths  # noqa: F401
        import nodes  # noqa: F401
        import server  # noqa: F401

        # Verify startup spawns zero subprocesses and does not eagerly import cv2/av/imageio_ffmpeg
        cls.pre_cv2 = "cv2" in sys.modules
        cls.pre_av = "av" in sys.modules
        cls.pre_iio = "imageio_ffmpeg" in sys.modules
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen called at startup!")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run called at startup!")):
            cls.mod = importlib.import_module(cls.pkg_name)
        cls.post_cv2 = "cv2" in sys.modules
        cls.post_av = "av" in sys.modules
        cls.post_iio = "imageio_ffmpeg" in sys.modules

        cls.mem_mod = importlib.import_module(f"{cls.pkg_name}._offline_memory")
        cls.utils_mod = importlib.import_module(f"{cls.pkg_name}.videohelpersuite.utils")
        cls.nodes_mod = importlib.import_module(f"{cls.pkg_name}.videohelpersuite.nodes")

    def test_01_lightweight_startup(self):
        self.assertEqual(self.pre_cv2, self.post_cv2, "cv2 must not be imported at startup")
        self.assertEqual(self.pre_av, self.post_av, "av must not be imported at startup")
        self.assertEqual(self.pre_iio, self.post_iio, "imageio_ffmpeg must not be imported at startup")
        self.assertEqual(len(self.mod.NODE_CLASS_MAPPINGS), 40)
        self.assertEqual(
            set(self.mod.NODE_CLASS_MAPPINGS.keys()),
            set(self.mod.NODE_DISPLAY_NAME_MAPPINGS.keys()),
        )
        # Ensure INPUT_TYPES() runs cleanly for every node without subprocesses
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen in INPUT_TYPES!")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run in INPUT_TYPES!")):
            for node_id, cls in self.mod.NODE_CLASS_MAPPINGS.items():
                if hasattr(cls, "INPUT_TYPES"):
                    schema = cls.INPUT_TYPES()
                    self.assertIsInstance(schema, dict, f"{node_id} INPUT_TYPES failed")

    def test_02_merge_images_height_mismatch_and_oom_guard(self):
        from comfy import memory_management

        node = self.mod.NODE_CLASS_MAPPINGS["VHS_MergeImages"]()
        a = torch.rand((2, 32, 48, 3), dtype=torch.float32)
        b = torch.rand((2, 64, 48, 3), dtype=torch.float32)  # Height differs, width matches!
        merged, count = node.merge(a, b, "match A", "bilinear", "center")
        self.assertEqual(count, 4)
        self.assertEqual(tuple(merged.shape), (4, 32, 48, 3))

        # Inject tight CPU budget: must refuse BEFORE allocation
        def tiny_cpu_guard(required_bytes, device, operation):
            if required_bytes > 1024:
                raise self.mem_mod.MemoryBudgetExceeded(f"injected refusal: {operation} ({required_bytes})")

        with mock.patch.object(memory_management, "check_cpu_allocation", side_effect=tiny_cpu_guard):
            with self.assertRaises(self.mem_mod.MemoryBudgetExceeded):
                node.merge(a, b, "match A", "bilinear", "center")

        # Recovery: small workflow succeeds immediately afterward
        merged2, count2 = node.merge(a, b, "match A", "bilinear", "center")
        self.assertEqual(count2, 4)
        self.assertTrue(torch.allclose(merged, merged2))

    def test_03_repeat_and_select_oom_guards(self):
        from comfy import memory_management

        rep = self.mod.NODE_CLASS_MAPPINGS["VHS_DuplicateImages"]()
        sel = self.mod.NODE_CLASS_MAPPINGS["VHS_SelectImages"]()
        imgs = torch.rand((2, 16, 16, 3), dtype=torch.float32)

        out, cnt = rep.duplicate_input(imgs, 3)
        self.assertEqual(cnt, 6)
        self.assertEqual(tuple(out.shape), (6, 16, 16, 3))

        # Huge multiply_by must fail at preflight check before torch.cat/repeat!
        with mock.patch.object(
            memory_management,
            "check_cpu_allocation",
            side_effect=lambda req, dev, op: (_ for _ in ()).throw(
                self.mem_mod.MemoryBudgetExceeded(f"refused {req}")
            ) if req > 1_000_000 else None,
        ):
            with self.assertRaises(self.mem_mod.MemoryBudgetExceeded):
                rep.duplicate_input(imgs, 100000)

        (selected,) = sel.select(out, "0,2,-1", True, True)
        self.assertEqual(tuple(selected.shape), (3, 16, 16, 3))

    def test_04_batched_vae_preallocation_and_guard(self):
        from comfy import memory_management

        class FakeVAE:
            downscale_ratio = 8
            latent_channels = 4

            def decode(self, z):
                b, _, h, w = z.shape
                return torch.ones((b, h * 8, w * 8, 3), dtype=torch.float32) * 0.5

            def encode(self, x):
                b, h, w, _ = x.shape
                return torch.ones((b, 4, h // 8, w // 8), dtype=torch.float32) * 0.25

            def vae_encode_crop_pixels(self, x):
                return x

        vae = FakeVAE()
        dec = self.mod.NODE_CLASS_MAPPINGS["VHS_VAEDecodeBatched"]()
        enc = self.mod.NODE_CLASS_MAPPINGS["VHS_VAEEncodeBatched"]()

        z = {"samples": torch.zeros((5, 4, 4, 4), dtype=torch.float32)}
        (decoded,) = dec.decode(vae, z, per_batch=2)
        self.assertEqual(tuple(decoded.shape), (5, 32, 32, 3))

        (re_encoded,) = enc.encode(vae, decoded, per_batch=2)
        self.assertEqual(tuple(re_encoded["samples"].shape), (5, 4, 4, 4))

        with mock.patch.object(
            memory_management,
            "check_cpu_allocation",
            side_effect=lambda req, dev, op: (_ for _ in ()).throw(
                self.mem_mod.MemoryBudgetExceeded("refused vae decode")
            ),
        ):
            with self.assertRaises(self.mem_mod.MemoryBudgetExceeded):
                dec.decode(vae, z, per_batch=2)

    def test_05_cuda_budget_injection(self):
        from comfy import model_management

        with mock.patch.object(model_management, "get_free_memory", return_value=10 * 1024 * 1024):
            # 9 MiB fits (10 MiB - 10% = 9 MiB)
            self.mem_mod.check_allocation(8 * 1024 * 1024, torch.device("cuda:0"), "cuda ok")
            # 9.5 MiB rejected
            with self.assertRaises(self.mem_mod.MemoryBudgetExceeded):
                self.mem_mod.check_allocation(int(9.5 * 1024 * 1024), torch.device("cuda:0"), "cuda oom")

    def test_06_video_roundtrip_cv_ffmpeg_images_audio_and_oom(self):
        from comfy import memory_management, system_memory
        import av

        with tempfile.TemporaryDirectory() as tmp:
            import folder_paths
            folder_paths.set_temp_directory(tmp)
            folder_paths.set_output_directory(tmp)
            # 1. Create synthetic 6-frame 64x48 mp4 with sine audio via PyAV (zero CLI dep)
            mp4_path = os.path.join(tmp, "sample.mp4")
            with av.open(mp4_path, mode="w") as cont:
                vstream = cont.add_stream("libx264", rate=8)
                vstream.width = 64
                vstream.height = 48
                vstream.pix_fmt = "yuv420p"
                astream = cont.add_stream("aac", rate=44100)
                astream.layout = "stereo"
                for idx in range(6):
                    arr = np.full((48, 64, 3), idx * 35 + 20, dtype=np.uint8)
                    vf = av.VideoFrame.from_ndarray(arr, format="rgb24")
                    vf.pts = idx
                    for pkt in vstream.encode(vf):
                        cont.mux(pkt)
                for pkt in vstream.encode(None):
                    cont.mux(pkt)
                t = np.linspace(0, 0.75, int(44100 * 0.75), endpoint=False, dtype=np.float32)
                sine = np.sin(2 * np.pi * 440.0 * t).astype(np.float32)
                stereo = np.stack([sine, sine], axis=0)
                resampler = av.AudioResampler(format=astream.codec_context.format.name, layout="stereo", rate=44100)
                af = av.AudioFrame.from_ndarray(stereo, format="fltp", layout="stereo")
                af.sample_rate = 44100
                for rf in resampler.resample(af):
                    for pkt in astream.encode(rf):
                        cont.mux(pkt)
                for rf in resampler.resample(None):
                    for pkt in astream.encode(rf):
                        cont.mux(pkt)
                for pkt in astream.encode(None):
                    cont.mux(pkt)

            # 2. LoadVideoPath (PyAV fallback / OpenCV path)
            load_cv = self.mod.NODE_CLASS_MAPPINGS["VHS_LoadVideoPath"]()
            imgs_cv, cnt_cv, audio_lazy, info_cv = load_cv.load_video(
                video=mp4_path,
                force_rate=0,
                custom_width=0,
                custom_height=0,
                frame_load_cap=0,
                skip_first_frames=0,
                select_every_nth=1,
            )
            self.assertEqual(cnt_cv, 6)
            self.assertEqual(tuple(imgs_cv.shape), (6, 48, 64, 3))
            self.assertEqual(imgs_cv.dtype, torch.float32)

            # 3. LoadVideoFFmpegPath (PyAV fallback / FFmpeg path)
            load_ff = self.mod.NODE_CLASS_MAPPINGS["VHS_LoadVideoFFmpegPath"]()
            imgs_ff, mask_ff, audio_ff, info_ff = load_ff.load_video(
                video=mp4_path,
                force_rate=0,
                custom_width=0,
                custom_height=0,
                frame_load_cap=4,
                start_time=0.0,
            )
            self.assertEqual(tuple(imgs_ff.shape), (4, 48, 64, 3))
            self.assertEqual(imgs_ff.dtype, torch.float32)

            # 4. Lazy audio materialization + legacy AudioToVHSAudio / VHSAudioToAudio roundtrip
            wf = audio_lazy["waveform"]
            self.assertEqual(wf.ndim, 3)
            self.assertGreater(wf.size(2), 0)
            to_vhs = self.mod.NODE_CLASS_MAPPINGS["VHS_AudioToVHSAudio"]()
            from_vhs = self.mod.NODE_CLASS_MAPPINGS["VHS_VHSAudioToAudio"]()
            (wav_fn,) = to_vhs.convert_audio(audio_lazy)
            (rt_audio,) = from_vhs.convert_audio(wav_fn)
            self.assertEqual(rt_audio["sample_rate"], audio_lazy["sample_rate"])
            self.assertGreater(rt_audio["waveform"].size(2), 0)

            # 5. Real ComfyUI RAMPressureInterrupt injection (1 byte over budget!) + recovery
            needed = 6 * 48 * 64 * 3 * 4
            with mock.patch.object(system_memory, "virtual_memory_available", return_value=needed - 1):
                with self.assertRaises((self.mem_mod.MemoryBudgetExceeded, memory_management.RAMPressureInterrupt)):
                    load_cv.load_video(
                        video=mp4_path,
                        force_rate=0,
                        custom_width=0,
                        custom_height=0,
                        frame_load_cap=0,
                        skip_first_frames=0,
                        select_every_nth=1,
                    )

            # Also verify memory_limit_mb works (upstream crashed with None *= int!)
            with self.assertRaises(self.mem_mod.MemoryBudgetExceeded):
                self.mod.videohelpersuite.load_video_nodes.load_video(
                    video=mp4_path,
                    force_rate=0,
                    custom_width=0,
                    custom_height=0,
                    frame_load_cap=0,
                    skip_first_frames=0,
                    select_every_nth=1,
                    memory_limit_mb=0.01,
                )

            # Recovery: small video load succeeds immediately after OOM refusal
            imgs_rec, cnt_rec, _, _ = load_cv.load_video(
                video=mp4_path,
                force_rate=0,
                custom_width=0,
                custom_height=0,
                frame_load_cap=2,
                skip_first_frames=0,
                select_every_nth=1,
            )
            self.assertEqual(cnt_rec, 2)

            # 6. LoadImagesPath (RGBA + OOM guard)
            img_dir = os.path.join(tmp, "imgs")
            os.makedirs(img_dir)
            for idx in range(3):
                im = Image.fromarray(np.full((32, 40, 4), idx * 50 + 20, dtype=np.uint8), mode="RGBA")
                im.save(os.path.join(img_dir, f"{idx:03d}.png"))
            load_imgs = self.mod.NODE_CLASS_MAPPINGS["VHS_LoadImagesPath"]()
            im_t, m_t, im_cnt = load_imgs.load_images(directory=img_dir)
            self.assertEqual(im_cnt, 3)
            self.assertEqual(tuple(im_t.shape), (3, 32, 40, 3))
            self.assertEqual(tuple(m_t.shape), (3, 32, 40))

            # LoadImagePath (single RGBA PNG)
            load_img_path = self.mod.NODE_CLASS_MAPPINGS["VHS_LoadImagePath"]()
            single_im, single_mask = load_img_path.load_image(
                image=os.path.join(img_dir, "000.png"), custom_width=0, custom_height=0
            )
            self.assertEqual(tuple(single_im.shape), (1, 32, 40, 3))
            self.assertEqual(tuple(single_mask.shape), (1, 32, 40))

            # 7. VideoCombine (h264-mp4 + audio mux, webm, image/gif)
            comb = self.mod.NODE_CLASS_MAPPINGS["VHS_VideoCombine"]()
            res = comb.combine_video(
                images=imgs_ff,
                frame_rate=8,
                loop_count=0,
                filename_prefix="vhs_test",
                format="video/h264-mp4",
                pingpong=False,
                save_output=False,
                audio=audio_lazy,
            )
            out_files = res["result"][0][1]
            self.assertTrue(any(f.endswith("-audio.mp4") and os.path.isfile(f) for f in out_files))

            res_gif = comb.combine_video(
                images=imgs_ff,
                frame_rate=8,
                loop_count=0,
                filename_prefix="vhs_gif_test",
                format="image/gif",
                pingpong=True,
                save_output=False,
            )
            self.assertTrue(any(f.endswith(".gif") and os.path.isfile(f) for f in res_gif["result"][0][1]))

            # 8. Unbatch
            unbatch = self.mod.NODE_CLASS_MAPPINGS["VHS_Unbatch"]
            (ub,) = asyncio.run(unbatch.execute([imgs_ff[:2], imgs_ff[2:]]))
            self.assertEqual(tuple(ub.shape), (4, 48, 64, 3))


if __name__ == "__main__":
    unittest.main(verbosity=2)
