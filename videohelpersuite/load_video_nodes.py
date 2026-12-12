import itertools
import math
import os
import re
import subprocess
import time

import numpy as np
import torch

import folder_paths
import nodes
from comfy.k_diffusion.utils import FolderOfImages
from comfy.utils import ProgressBar, common_upscale
from .._offline_memory import (
    MemoryBudgetExceeded,
    check_allocation,
    checked_mul,
    estimate_cgroup_cpu_available_bytes,
)
from .logger import logger
from .utils import (
    BIGMAX,
    DIMMAX,
    ENCODE_ARGS,
    calculate_file_hash,
    floatOrInt,
    get_ffmpeg_path,
    hash_path,
    imageOrLatent,
    is_url,
    lazy_get_audio,
    strip_path,
    try_download_video,
    validate_path,
)

video_extensions = ["webm", "mp4", "mkv", "gif", "mov"]

VHSLoadFormats = {
    "None": {},
    "AnimateDiff": {"target_rate": 8, "dim": (8, 0, 512, 512)},
    "Mochi": {"target_rate": 24, "dim": (16, 0, 848, 480), "frames": (6, 1)},
    "LTXV": {"target_rate": 24, "dim": (32, 0, 768, 512), "frames": (8, 1)},
    "Hunyuan": {"target_rate": 24, "dim": (16, 0, 848, 480), "frames": (4, 1)},
    "Cosmos": {"target_rate": 24, "dim": (16, 0, 1280, 704), "frames": (8, 1)},
    "Wan": {"target_rate": 16, "dim": (8, 0, 832, 480), "frames": (4, 1)},
    "H3": {"target_rate": 24, "dim": (32, 0, 1344, 768), "frames": (17, 5)},
}

if not hasattr(nodes, "VHSLoadFormats"):
    nodes.VHSLoadFormats = {}


def get_load_formats():
    formats = {}
    formats.update(nodes.VHSLoadFormats)
    formats.update(VHSLoadFormats)
    return (list(formats.keys()), {"default": "AnimateDiff", "formats": formats})


def get_format(format):
    if format in VHSLoadFormats:
        return VHSLoadFormats[format]
    return nodes.VHSLoadFormats.get(format, {})


def is_gif(filename) -> bool:
    file_parts = filename.split(".")
    return len(file_parts) > 1 and file_parts[-1].lower() == "gif"


def target_size(width, height, custom_width, custom_height, downscale_ratio=8) -> tuple[int, int]:
    if downscale_ratio is None:
        downscale_ratio = 8
    if custom_width == 0 and custom_height == 0:
        pass
    elif custom_height == 0:
        height *= custom_width / width
        width = custom_width
    elif custom_width == 0:
        width *= custom_height / height
        height = custom_height
    else:
        width = custom_width
        height = custom_height
    width = max(downscale_ratio, int(width / downscale_ratio + 0.5) * downscale_ratio)
    height = max(downscale_ratio, int(height / downscale_ratio + 0.5) * downscale_ratio)
    return (width, height)


def cv_frame_generator(
    video,
    force_rate,
    frame_load_cap,
    skip_first_frames,
    select_every_nth,
    meta_batch=None,
    unique_id=None,
):
    try:
        import cv2  # Lazy import: keep ComfyUI startup lightweight
    except ImportError:
        from ._pyav_backend import av_cv_frame_generator

        yield from av_cv_frame_generator(
            video,
            force_rate,
            frame_load_cap,
            skip_first_frames,
            select_every_nth,
            meta_batch=meta_batch,
            unique_id=unique_id,
        )
        return

    video_cap = cv2.VideoCapture(video)
    try:
        if not video_cap.isOpened() or not video_cap.grab():
            raise ValueError(f"{video} could not be loaded with cv.")

        fps = float(video_cap.get(cv2.CAP_PROP_FPS) or 0.0)
        if not math.isfinite(fps) or fps <= 0:
            fps = 1.0
        width = int(video_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(video_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(video_cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = (total_frames / fps) if total_frames > 0 else 0.0

        if width <= 0 or height <= 0:
            ret, frame = video_cap.retrieve()
            if not ret or frame is None:
                raise ValueError(f"{video} returned an empty first frame.")
            height, width, _ = frame.shape

        total_frame_count = 0
        total_frames_evaluated = -1
        frames_added = 0
        base_frame_time = 1.0 / fps
        prev_frame = None

        if force_rate == 0:
            target_frame_time = base_frame_time
        else:
            target_frame_time = 1.0 / force_rate

        if total_frames > 0:
            if force_rate != 0:
                yieldable_frames = int(total_frames / fps * force_rate)
            else:
                yieldable_frames = total_frames
            if skip_first_frames > 0:
                yieldable_frames = max(0, yieldable_frames - skip_first_frames)
            if select_every_nth and select_every_nth > 1:
                yieldable_frames = (yieldable_frames + select_every_nth - 1) // select_every_nth
            if frame_load_cap != 0:
                yieldable_frames = min(frame_load_cap, yieldable_frames)
        else:
            yieldable_frames = 0

        yield (width, height, fps, duration, total_frames, target_frame_time, yieldable_frames)

        pbar = ProgressBar(yieldable_frames)
        time_offset = target_frame_time
        while video_cap.isOpened():
            if time_offset < target_frame_time:
                is_returned = video_cap.grab()
                if not is_returned:
                    break
                time_offset += base_frame_time
            if time_offset < target_frame_time:
                continue
            time_offset -= target_frame_time

            total_frame_count += 1
            if total_frame_count <= skip_first_frames:
                continue
            total_frames_evaluated += 1

            if total_frames_evaluated % select_every_nth != 0:
                continue

            ret, frame = video_cap.retrieve()
            if not ret or frame is None:
                break
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = np.array(frame, dtype=np.float32)
            torch.from_numpy(frame).div_(255.0)
            if prev_frame is not None:
                inp = yield prev_frame
                if inp is not None:
                    return
            prev_frame = frame
            frames_added += 1
            if pbar is not None:
                pbar.update_absolute(frames_added, yieldable_frames)
            if frame_load_cap > 0 and frames_added >= frame_load_cap:
                break
        if meta_batch is not None:
            meta_batch.inputs.pop(unique_id, None)
            meta_batch.has_closed_inputs = True
        if prev_frame is not None:
            yield prev_frame
    finally:
        video_cap.release()


def ffmpeg_frame_generator(
    video,
    force_rate,
    frame_load_cap,
    start_time,
    custom_width,
    custom_height,
    downscale_ratio=8,
    meta_batch=None,
    unique_id=None,
):
    ffmpeg_path = get_ffmpeg_path()
    if ffmpeg_path is None:
        from ._pyav_backend import av_ffmpeg_frame_generator

        yield from av_ffmpeg_frame_generator(
            video,
            force_rate,
            frame_load_cap,
            start_time,
            custom_width,
            custom_height,
            downscale_ratio=downscale_ratio,
            meta_batch=meta_batch,
            unique_id=unique_id,
        )
        return

    args_input = ["-i", video]
    args_dummy = [ffmpeg_path] + args_input + ["-c", "copy", "-frames:v", "1", "-f", "null", "-"]
    size_base = None
    fps_base = None
    try:
        dummy_res = subprocess.run(
            args_dummy,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "An error occurred in the ffmpeg subprocess:\n" + e.stderr.decode(*ENCODE_ARGS)
        ) from e
    lines = dummy_res.stderr.decode(*ENCODE_ARGS)
    if "Video: vp9 " in lines:
        args_input = ["-c:v", "libvpx-vp9"] + args_input
        args_dummy = [ffmpeg_path] + args_input + ["-c", "copy", "-frames:v", "1", "-f", "null", "-"]
        try:
            dummy_res = subprocess.run(
                args_dummy,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "An error occurred in the ffmpeg subprocess:\n" + e.stderr.decode(*ENCODE_ARGS)
            ) from e
        lines = dummy_res.stderr.decode(*ENCODE_ARGS)

    alpha = False
    for line in lines.split("\n"):
        match = re.search(r"^ *Stream .* Video.*, ([1-9]|\d{2,})x(\d+)", line)
        if match is not None:
            size_base = [int(match.group(1)), int(match.group(2))]
            fps_match = re.search(r", ([\d\.]+) fps", line)
            fps_base = float(fps_match.group(1)) if fps_match else 1.0
            if fps_base <= 0:
                fps_base = 1.0
            alpha = re.search(r"(yuva|rgba|bgra|gbra)", line) is not None
            break
    else:
        raise RuntimeError("Failed to parse video/image information. FFMPEG output:\n" + lines)

    durs_match = re.search(r"Duration: (\d+:\d+:\d+\.\d+),", lines)
    if durs_match:
        durs = durs_match.group(1).split(":")
        duration = int(durs[0]) * 3600 + int(durs[1]) * 60 + float(durs[2])
    else:
        duration = 0.0

    if start_time > 0:
        if start_time > 4:
            post_seek = ["-ss", "4"]
            args_input = ["-ss", str(start_time - 4)] + args_input
        else:
            post_seek = ["-ss", str(start_time)]
    else:
        post_seek = []

    args_all_frames = (
        [ffmpeg_path, "-v", "error", "-an"] + args_input + ["-pix_fmt", "rgba64le"] + post_seek
    )

    vfilters = []
    if force_rate != 0:
        vfilters.append("fps=fps=" + str(force_rate))
    if custom_width != 0 or custom_height != 0:
        size = target_size(
            size_base[0],
            size_base[1],
            custom_width,
            custom_height,
            downscale_ratio=downscale_ratio,
        )
        ar = float(size[0]) / float(size[1])
        if abs(size_base[0] * ar - size_base[1]) >= 1:
            vfilters.append(f"crop=if(gt({ar}\\,a)\\,iw\\,ih*{ar}):if(gt({ar}\\,a)\\,iw/{ar}\\,ih)")
        vfilters.append(f"scale={':'.join(map(str, size))}")
    else:
        size = size_base
    if vfilters:
        args_all_frames += ["-vf", ",".join(vfilters)]

    effective_dur = max(0.0, duration - start_time) if duration > 0 else 0.0
    yieldable_frames = (force_rate or fps_base) * effective_dur
    if frame_load_cap > 0:
        args_all_frames += ["-frames:v", str(frame_load_cap)]
        yieldable_frames = min(yieldable_frames, frame_load_cap) if yieldable_frames > 0 else frame_load_cap

    yield (
        size_base[0],
        size_base[1],
        fps_base,
        duration,
        fps_base * duration,
        1.0 / (force_rate or fps_base),
        yieldable_frames,
        size[0],
        size[1],
        alpha,
    )

    args_all_frames += ["-f", "rawvideo", "-"]
    pbar = ProgressBar(yieldable_frames)
    bpi = checked_mul(size[0], size[1], 8)
    # Guard single-frame decode buffer + float32 conversion buffer before spawning ffmpeg
    check_allocation(bpi + checked_mul(size[0], size[1], 4, 4), torch.device("cpu"), "VHS FFmpeg frame buffer")

    proc = subprocess.Popen(
        args_all_frames,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
    )
    scale = np.float32(1.0 / 65535.0)
    u16_le = np.dtype(np.uint16).newbyteorder("<")
    prev_frame = None
    try:
        current_bytes = bytearray(bpi)
        mv = memoryview(current_bytes)
        current_offset = 0
        while True:
            bytes_read = proc.stdout.read(bpi - current_offset)
            if bytes_read is None:
                time.sleep(0.05)
                continue
            n = len(bytes_read)
            if n == 0:
                break
            mv[current_offset : current_offset + n] = bytes_read
            current_offset += n
            if current_offset == bpi:
                if prev_frame is not None:
                    inp = yield prev_frame
                    pbar.update(1)
                    if inp is not None:
                        return
                arr = np.frombuffer(current_bytes, dtype=u16_le).reshape(size[1], size[0], 4)
                if not alpha:
                    arr = arr[:, :, :3]
                prev_frame = arr.astype(np.float32)
                prev_frame *= scale
                current_offset = 0
    except BrokenPipeError as e:
        err = proc.stderr.read().decode(*ENCODE_ARGS) if proc.stderr is not None else ""
        raise RuntimeError("An error occurred in the ffmpeg subprocess:\n" + err) from e
    finally:
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                    proc.wait(timeout=3)
                except Exception:
                    pass
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass

    if meta_batch is not None:
        meta_batch.inputs.pop(unique_id, None)
        meta_batch.has_closed_inputs = True
    if prev_frame is not None:
        yield prev_frame


def batched(it, n):
    while batch := tuple(itertools.islice(it, n)):
        yield batch


def batched_vae_encode(images, vae, frames_per_batch):
    for batch in batched(images, frames_per_batch):
        image_batch = torch.from_numpy(np.array(batch))
        encoded = vae.encode(image_batch)
        yield from encoded.detach().cpu().numpy()


def _safe_resize_batch_size(width, height, new_width, new_height, meta_batch=None):
    # Keep resize scratch memory bounded (<= 256 MiB for src + dst float32 buffers)
    per_frame_work = checked_mul(width, height, 3, 4) + checked_mul(new_width, new_height, 3, 4)
    max_work_bytes = 256 * 1024 * 1024
    by_work = max(1, max_work_bytes // max(1, per_frame_work))
    by_pixels = (1920 * 1080 * 16) // max(1, width * height) or 1
    frames_per_batch = min(by_work, by_pixels)
    if meta_batch is not None:
        frames_per_batch = min(frames_per_batch, meta_batch.frames_per_batch)
    return max(1, frames_per_batch)


def resized_cv_frame_gen(custom_width, custom_height, downscale_ratio, **kwargs):
    gen = cv_frame_generator(**kwargs)
    try:
        info = next(gen)
        width, height = info[0], info[1]
        if custom_width != 0 or custom_height != 0 or downscale_ratio is not None:
            new_size = target_size(width, height, custom_width, custom_height, downscale_ratio)
            yield (*info, new_size[0], new_size[1], False)
            if new_size[0] != width or new_size[1] != height:
                frames_per_batch = _safe_resize_batch_size(
                    width, height, new_size[0], new_size[1], kwargs.get("meta_batch")
                )

                def rescale(frame_batch):
                    n = len(frame_batch)
                    req = checked_mul(n, height, width, 3, 4) + checked_mul(n, new_size[1], new_size[0], 3, 4)
                    check_allocation(req, torch.device("cpu"), "VHS LoadVideo resize batch")
                    s = torch.from_numpy(np.stack(frame_batch, axis=0))
                    s = s.movedim(-1, 1)
                    s = common_upscale(s, new_size[0], new_size[1], "lanczos", "center")
                    return s.movedim(1, -1).numpy()

                yield from itertools.chain.from_iterable(map(rescale, batched(gen, frames_per_batch)))
                return
        else:
            yield (*info, info[0], info[1], False)
        yield from gen
    finally:
        gen.close()


def _collect_frames_guarded(gen, frame_shape, planned_frames, max_loadable_frames, operation):
    """Materialize float32 frames from a generator with preflight and incremental OOM guards."""
    frame_bytes = checked_mul(*frame_shape, 4)
    if planned_frames > 0:
        if max_loadable_frames is not None and planned_frames > max_loadable_frames:
            raise MemoryBudgetExceeded(
                f"{operation} plans to load {planned_frames} frames "
                f"({checked_mul(planned_frames, frame_bytes) / 2**20:.1f} MiB), "
                f"exceeding the maximum loadable budget of {max_loadable_frames} frames."
            )
        check_allocation(checked_mul(planned_frames, frame_bytes), torch.device("cpu"), operation)
        output = torch.empty((planned_frames, *frame_shape), dtype=torch.float32, device="cpu")
        loaded = 0
        for frame in gen:
            if max_loadable_frames is not None and loaded >= max_loadable_frames:
                raise MemoryBudgetExceeded(
                    f"{operation} hit memory limit after loading {loaded} frames."
                )
            if loaded >= output.shape[0]:
                # Video yielded slightly more frames than header estimate; grow carefully
                extra_cap = max(16, output.shape[0] // 4)
                new_cap = output.shape[0] + extra_cap
                if max_loadable_frames is not None:
                    new_cap = min(new_cap, max_loadable_frames)
                check_allocation(checked_mul(new_cap, frame_bytes), torch.device("cpu"), f"{operation} grow")
                grown = torch.empty((new_cap, *frame_shape), dtype=torch.float32, device="cpu")
                grown[:loaded] = output[:loaded]
                output = grown
            output[loaded] = torch.from_numpy(np.ascontiguousarray(frame, dtype=np.float32))
            loaded += 1
        if loaded == 0:
            return torch.empty((0, *frame_shape), dtype=torch.float32, device="cpu")
        if loaded < output.shape[0]:
            return output[:loaded].clone()
        return output

    # Unknown frame count (e.g. stream / VFR without header count): accumulate in guarded chunks
    chunk_len = max(1, min(32, (64 * 1024 * 1024) // max(1, frame_bytes)))
    chunks = []
    buf = []
    total = 0
    for frame in gen:
        if max_loadable_frames is not None and total >= max_loadable_frames:
            raise MemoryBudgetExceeded(f"{operation} hit memory limit after loading {total} frames.")
        # Account for already-accumulated chunks + final contiguous copy
        check_allocation(checked_mul(total + 1, frame_bytes, 2), torch.device("cpu"), operation)
        buf.append(np.ascontiguousarray(frame, dtype=np.float32))
        total += 1
        if len(buf) >= chunk_len:
            chunks.append(torch.from_numpy(np.stack(buf, axis=0)))
            buf.clear()
    if buf:
        chunks.append(torch.from_numpy(np.stack(buf, axis=0)))
        buf.clear()
    if total == 0:
        return torch.empty((0, *frame_shape), dtype=torch.float32, device="cpu")
    if len(chunks) == 1:
        return chunks[0]
    check_allocation(checked_mul(total, frame_bytes), torch.device("cpu"), f"{operation} concat")
    output = torch.empty((total, *frame_shape), dtype=torch.float32, device="cpu")
    offset = 0
    while chunks:
        c = chunks.pop(0)
        n = c.shape[0]
        output[offset : offset + n] = c
        offset += n
        del c
    return output


def load_video(
    meta_batch=None,
    unique_id=None,
    memory_limit_mb=None,
    vae=None,
    generator=resized_cv_frame_gen,
    format="None",
    **kwargs,
):
    if "force_size" in kwargs:
        kwargs.pop("force_size")
        logger.warning("force_size has been removed. Did you reload the webpage after updating?")
    format_cfg = get_format(format)
    kwargs["video"] = strip_path(kwargs["video"])
    if vae is not None:
        downscale_ratio = getattr(vae, "downscale_ratio", 8)
    else:
        downscale_ratio = format_cfg.get("dim", (1,))[0]

    created_gen = False
    if meta_batch is None or unique_id not in meta_batch.inputs:
        gen = generator(
            meta_batch=meta_batch,
            unique_id=unique_id,
            downscale_ratio=downscale_ratio,
            **kwargs,
        )
        created_gen = True
        (
            width,
            height,
            fps,
            duration,
            total_frames,
            target_frame_time,
            yieldable_frames,
            new_width,
            new_height,
            alpha,
        ) = next(gen)
        if meta_batch is not None:
            meta_batch.inputs[unique_id] = (
                gen,
                width,
                height,
                fps,
                duration,
                total_frames,
                target_frame_time,
                yieldable_frames,
                new_width,
                new_height,
                alpha,
            )
            if yieldable_frames:
                meta_batch.total_frames = min(meta_batch.total_frames, yieldable_frames)
    else:
        (
            gen,
            width,
            height,
            fps,
            duration,
            total_frames,
            target_frame_time,
            yieldable_frames,
            new_width,
            new_height,
            alpha,
        ) = meta_batch.inputs[unique_id]

    try:
        # Compute accurate per-frame memory footprint (fixing upstream's inverted vae branch)
        if vae is not None:
            vw = max(1, new_width // downscale_ratio)
            vh = max(1, new_height // downscale_ratio)
            latent_channels = getattr(vae, "latent_channels", 4)
            frame_shape = (latent_channels, vh, vw)
            frame_bytes = checked_mul(latent_channels, vh, vw, 4)
        else:
            img_channels = 4 if alpha else 3
            frame_shape = (new_height, new_width, img_channels)
            frame_bytes = checked_mul(new_height, new_width, img_channels, 4)

        # Compute explicit or container-aware CPU RAM ceiling
        if memory_limit_mb is not None:
            memory_limit = max(0, int(memory_limit_mb * (2**20)))
        else:
            memory_limit = estimate_cgroup_cpu_available_bytes()

        max_loadable_frames = None
        if memory_limit is not None:
            max_loadable_frames = max(0, memory_limit // max(1, frame_bytes))

        if meta_batch is not None:
            if "frames" in format_cfg:
                if meta_batch.frames_per_batch % format_cfg["frames"][0] != format_cfg["frames"][1]:
                    error = (meta_batch.frames_per_batch - format_cfg["frames"][1]) % format_cfg["frames"][0]
                    suggested = meta_batch.frames_per_batch - error
                    if error > format_cfg["frames"][0] / 2:
                        suggested += format_cfg["frames"][0]
                    raise RuntimeError(
                        f"The chosen frames per batch is incompatible with the selected format. Try {suggested}"
                    )
            if max_loadable_frames is not None and meta_batch.frames_per_batch > max_loadable_frames:
                raise MemoryBudgetExceeded(
                    f"Meta Batch set to {meta_batch.frames_per_batch} frames "
                    f"but only {max_loadable_frames} can fit in memory."
                )
            planned_frames = int(meta_batch.frames_per_batch)
            active_gen = itertools.islice(gen, meta_batch.frames_per_batch)
        else:
            planned_frames = int(math.ceil(yieldable_frames)) if yieldable_frames and yieldable_frames > 0 else 0
            cap = kwargs.get("frame_load_cap", 0) or 0
            if cap > 0:
                planned_frames = min(planned_frames, cap) if planned_frames > 0 else cap
            active_gen = gen

        if vae is not None:
            frames_per_batch = _safe_resize_batch_size(
                new_width, new_height, new_width, new_height, meta_batch
            )
            encode_batch_bytes = checked_mul(frames_per_batch, new_height, new_width, 4 if alpha else 3, 4)
            check_allocation(encode_batch_bytes, torch.device("cpu"), "VHS LoadVideo VAE encode batch")
            active_gen = batched_vae_encode(active_gen, vae, frames_per_batch)

        images = _collect_frames_guarded(
            active_gen,
            frame_shape,
            planned_frames,
            max_loadable_frames,
            "VHS LoadVideo",
        )
    except BaseException:
        if meta_batch is None and created_gen:
            gen.close()
        raise
    finally:
        if meta_batch is None:
            gen.close()

    if len(images) == 0:
        raise RuntimeError("No frames generated")

    if "frames" in format_cfg and len(images) % format_cfg["frames"][0] != format_cfg["frames"][1]:
        err_msg = (
            f"The number of frames loaded {len(images)}, "
            "does not match the requirements of the currently selected format."
        )
        if len(format_cfg["frames"]) > 2 and format_cfg["frames"][2]:
            raise RuntimeError(err_msg)
        div, mod = format_cfg["frames"][:2]
        frames = (len(images) - mod) // div * div + mod
        images = images[:frames]

    if "start_time" in kwargs:
        start_time = kwargs["start_time"]
    else:
        start_time = kwargs["skip_first_frames"] * target_frame_time
    target_frame_time *= kwargs.get("select_every_nth", 1)
    audio = lazy_get_audio(kwargs["video"], start_time, kwargs["frame_load_cap"] * target_frame_time)

    video_info = {
        "source_fps": fps,
        "source_frame_count": total_frames,
        "source_duration": duration,
        "source_width": width,
        "source_height": height,
        "loaded_fps": 1.0 / target_frame_time,
        "loaded_frame_count": len(images),
        "loaded_duration": len(images) * target_frame_time,
        "loaded_width": new_width,
        "loaded_height": new_height,
    }
    if vae is None:
        return (images, len(images), audio, video_info)
    return ({"samples": images}, len(images), audio, video_info)


class LoadVideoUpload:
    @classmethod
    def INPUT_TYPES(s):
        input_dir = folder_paths.get_input_directory()
        files = []
        if os.path.isdir(input_dir):
            for f in os.listdir(input_dir):
                if os.path.isfile(os.path.join(input_dir, f)):
                    file_parts = f.split(".")
                    if len(file_parts) > 1 and (file_parts[-1].lower() in video_extensions):
                        files.append(f)
        return {
            "required": {
                "video": (sorted(files),),
                "force_rate": (floatOrInt, {"default": 0, "min": 0, "max": 60, "step": 1, "disable": 0}),
                "custom_width": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "custom_height": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "frame_load_cap": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1, "disable": 0}),
                "skip_first_frames": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
            },
            "optional": {
                "meta_batch": ("VHS_BatchManager",),
                "vae": ("VAE",),
                "format": get_load_formats(),
            },
            "hidden": {
                "force_size": "STRING",
                "unique_id": "UNIQUE_ID",
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = (imageOrLatent, "INT", "AUDIO", "VHS_VIDEOINFO")
    RETURN_NAMES = ("IMAGE", "frame_count", "audio", "video_info")
    FUNCTION = "load_video"

    def load_video(self, **kwargs):
        kwargs["video"] = folder_paths.get_annotated_filepath(strip_path(kwargs["video"]))
        return load_video(**kwargs)

    @classmethod
    def IS_CHANGED(s, video, **kwargs):
        image_path = folder_paths.get_annotated_filepath(video)
        return calculate_file_hash(image_path)

    @classmethod
    def VALIDATE_INPUTS(s, video):
        if not folder_paths.exists_annotated_filepath(video):
            return "Invalid video file: {}".format(video)
        return True


class LoadVideoPath:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "video": (
                    "STRING",
                    {"placeholder": "X://insert/path/here.mp4", "vhs_path_extensions": video_extensions},
                ),
                "force_rate": (floatOrInt, {"default": 0, "min": 0, "max": 60, "step": 1, "disable": 0}),
                "custom_width": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "custom_height": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "frame_load_cap": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1, "disable": 0}),
                "skip_first_frames": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
            },
            "optional": {
                "meta_batch": ("VHS_BatchManager",),
                "vae": ("VAE",),
                "format": get_load_formats(),
            },
            "hidden": {
                "force_size": "STRING",
                "unique_id": "UNIQUE_ID",
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = (imageOrLatent, "INT", "AUDIO", "VHS_VIDEOINFO")
    RETURN_NAMES = ("IMAGE", "frame_count", "audio", "video_info")
    FUNCTION = "load_video"

    def load_video(self, **kwargs):
        if kwargs["video"] is None or validate_path(kwargs["video"]) != True:
            raise ValueError("video is not a valid path: " + str(kwargs["video"]))
        if is_url(kwargs["video"]):
            kwargs["video"] = try_download_video(kwargs["video"]) or kwargs["video"]
        return load_video(**kwargs)

    @classmethod
    def IS_CHANGED(s, video, **kwargs):
        return hash_path(video)

    @classmethod
    def VALIDATE_INPUTS(s, video):
        return validate_path(video, allow_none=True)


class LoadVideoFFmpegUpload:
    @classmethod
    def INPUT_TYPES(s):
        input_dir = folder_paths.get_input_directory()
        files = []
        if os.path.isdir(input_dir):
            for f in os.listdir(input_dir):
                if os.path.isfile(os.path.join(input_dir, f)):
                    file_parts = f.split(".")
                    if len(file_parts) > 1 and (file_parts[-1].lower() in video_extensions):
                        files.append(f)
        return {
            "required": {
                "video": (sorted(files),),
                "force_rate": (floatOrInt, {"default": 0, "min": 0, "max": 60, "step": 1, "disable": 0}),
                "custom_width": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "custom_height": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "frame_load_cap": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1, "disable": 0}),
                "start_time": (
                    "FLOAT",
                    {"default": 0, "min": 0, "max": BIGMAX, "step": 0.001, "widgetType": "VHSTIMESTAMP"},
                ),
            },
            "optional": {
                "meta_batch": ("VHS_BatchManager",),
                "vae": ("VAE",),
                "format": get_load_formats(),
            },
            "hidden": {
                "force_size": "STRING",
                "unique_id": "UNIQUE_ID",
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = (imageOrLatent, "MASK", "AUDIO", "VHS_VIDEOINFO")
    RETURN_NAMES = ("IMAGE", "mask", "audio", "video_info")
    FUNCTION = "load_video"

    def load_video(self, **kwargs):
        kwargs["video"] = folder_paths.get_annotated_filepath(strip_path(kwargs["video"]))
        image, _, audio, video_info = load_video(**kwargs, generator=ffmpeg_frame_generator)
        if isinstance(image, dict):
            return (image, None, audio, video_info)
        if image.size(3) == 4:
            return (image[:, :, :, :3], 1 - image[:, :, :, 3], audio, video_info)
        return (image, torch.zeros(image.size(0), 64, 64, device="cpu"), audio, video_info)

    @classmethod
    def IS_CHANGED(s, video, **kwargs):
        image_path = folder_paths.get_annotated_filepath(video)
        return calculate_file_hash(image_path)

    @classmethod
    def VALIDATE_INPUTS(s, video):
        if not folder_paths.exists_annotated_filepath(video):
            return "Invalid video file: {}".format(video)
        return True


class LoadVideoFFmpegPath:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "video": (
                    "STRING",
                    {"placeholder": "X://insert/path/here.mp4", "vhs_path_extensions": video_extensions},
                ),
                "force_rate": (floatOrInt, {"default": 0, "min": 0, "max": 60, "step": 1, "disable": 0}),
                "custom_width": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "custom_height": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "disable": 0}),
                "frame_load_cap": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1, "disable": 0}),
                "start_time": (
                    "FLOAT",
                    {"default": 0, "min": 0, "max": BIGMAX, "step": 0.001, "widgetType": "VHSTIMESTAMP"},
                ),
            },
            "optional": {
                "meta_batch": ("VHS_BatchManager",),
                "vae": ("VAE",),
                "format": get_load_formats(),
            },
            "hidden": {
                "force_size": "STRING",
                "unique_id": "UNIQUE_ID",
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = (imageOrLatent, "MASK", "AUDIO", "VHS_VIDEOINFO")
    RETURN_NAMES = ("IMAGE", "mask", "audio", "video_info")
    FUNCTION = "load_video"

    def load_video(self, **kwargs):
        if kwargs["video"] is None or validate_path(kwargs["video"]) != True:
            raise ValueError("video is not a valid path: " + str(kwargs["video"]))
        if is_url(kwargs["video"]):
            kwargs["video"] = try_download_video(kwargs["video"]) or kwargs["video"]
        image, _, audio, video_info = load_video(**kwargs, generator=ffmpeg_frame_generator)
        if isinstance(image, dict):
            return (image, None, audio, video_info)
        if image.size(3) == 4:
            return (image[:, :, :, :3], 1 - image[:, :, :, 3], audio, video_info)
        return (image, torch.zeros(image.size(0), 64, 64, device="cpu"), audio, video_info)

    @classmethod
    def IS_CHANGED(s, video, **kwargs):
        return hash_path(video)

    @classmethod
    def VALIDATE_INPUTS(s, video):
        return validate_path(video, allow_none=True)


class LoadImagePath:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": (
                    "STRING",
                    {
                        "placeholder": "X://insert/path/here.png",
                        "vhs_path_extensions": sorted(FolderOfImages.IMG_EXTENSIONS),
                    },
                ),
                "custom_width": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "step": 8, "disable": 0}),
                "custom_height": ("INT", {"default": 0, "min": 0, "max": DIMMAX, "step": 8, "disable": 0}),
            },
            "optional": {
                "vae": ("VAE",),
            },
            "hidden": {
                "force_size": "STRING",
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = (imageOrLatent, "MASK")
    RETURN_NAMES = ("IMAGE", "mask")
    FUNCTION = "load_image"

    def load_image(self, **kwargs):
        if kwargs["image"] is None or validate_path(kwargs["image"]) != True:
            raise ValueError("image is not a valid path: " + str(kwargs["image"]))
        kwargs.update({"video": kwargs["image"], "force_rate": 0, "frame_load_cap": 0, "start_time": 0})
        kwargs.pop("image")
        image, _, _, _ = load_video(**kwargs, generator=ffmpeg_frame_generator)
        if isinstance(image, dict):
            return (image, None)
        if image.size(3) == 4:
            return (image[:, :, :, :3], 1 - image[:, :, :, 3])
        return (image, torch.zeros(image.size(0), 64, 64, device="cpu"))

    @classmethod
    def IS_CHANGED(s, image, **kwargs):
        return hash_path(image)

    @classmethod
    def VALIDATE_INPUTS(s, image):
        return validate_path(image, allow_none=True)
