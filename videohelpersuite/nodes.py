import datetime
import functools
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
from string import Template

import numpy as np
import torch
from PIL import ExifTags, Image
from PIL.PngImagePlugin import PngInfo

import folder_paths
from comfy.utils import ProgressBar
from comfy_api.v0_0_2 import IO
from .._offline_memory import check_allocation, checked_mul, tensor_bytes
from .batched_nodes import VAEDecodeBatched, VAEEncodeBatched
from .image_latent_nodes import (
    GetImageCount,
    GetLatentCount,
    GetMaskCount,
    MergeImages,
    MergeLatents,
    MergeMasks,
    RepeatImages,
    RepeatLatents,
    RepeatMasks,
    SelectEveryNthImage,
    SelectEveryNthLatent,
    SelectEveryNthMask,
    SelectImages,
    SelectLatents,
    SelectMasks,
    SplitImages,
    SplitLatents,
    SplitMasks,
)
from .load_images_nodes import LoadImagesFromDirectoryPath, LoadImagesFromDirectoryUpload
from .load_video_nodes import (
    LoadImagePath,
    LoadVideoFFmpegPath,
    LoadVideoFFmpegUpload,
    LoadVideoPath,
    LoadVideoUpload,
)
from .logger import logger
from .utils import (
    BIGMAX,
    ENCODE_ARGS,
    ContainsAll,
    _parse_audio_channels,
    cached,
    floatOrInt,
    get_audio,
    get_ffmpeg_path,
    get_gifski_path,
    hash_path,
    imageOrLatent,
    is_url,
    merge_filter_args,
    requeue_workflow,
    strip_path,
    try_download_video,
    validate_path,
)

if "VHS_video_formats" not in folder_paths.folder_names_and_paths:
    folder_paths.folder_names_and_paths["VHS_video_formats"] = ((), {".json"})
if len(folder_paths.folder_names_and_paths["VHS_video_formats"][1]) == 0:
    folder_paths.folder_names_and_paths["VHS_video_formats"][1].add(".json")
audio_extensions = ["mp3", "mp4", "wav", "ogg"]


def flatten_list(l):
    ret = []
    for e in l:
        if isinstance(e, list):
            ret.extend(e)
        else:
            ret.append(e)
    return ret


def iterate_format(video_format, for_widgets=True):
    """Provides an iterator over widgets, or arguments."""

    def indirector(cont, index):
        if isinstance(cont[index], list) and (
            not for_widgets or (len(cont[index]) > 1 and not isinstance(cont[index][1], dict))
        ):
            inp = yield cont[index]
            if inp is not None:
                cont[index] = inp
                yield

    for k in video_format:
        if k == "extra_widgets":
            if for_widgets:
                yield from video_format["extra_widgets"]
        elif k.endswith("_pass"):
            for i in range(len(video_format[k])):
                yield from indirector(video_format[k], i)
            if not for_widgets:
                video_format[k] = flatten_list(video_format[k])
        else:
            yield from indirector(video_format, k)


base_formats_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "video_formats")


@cached(5)
def get_video_formats():
    format_files = {}
    for format_name in folder_paths.get_filename_list("VHS_video_formats"):
        format_files[format_name] = folder_paths.get_full_path("VHS_video_formats", format_name)
    for item in os.scandir(base_formats_dir):
        if not item.is_file() or not item.name.endswith(".json"):
            continue
        format_files[item.name[:-5]] = item.path
    formats = []
    format_widgets = {}
    gifski_path = get_gifski_path()
    for format_name, path in sorted(format_files.items()):
        with open(path, "r", encoding="utf-8") as stream:
            video_format = json.load(stream)
        if "gifski_pass" in video_format and gifski_path is None:
            continue
        widgets = list(iterate_format(video_format))
        formats.append("video/" + format_name)
        if len(widgets) > 0:
            format_widgets["video/" + format_name] = widgets
    return formats, format_widgets


def apply_format_widgets(format_name, kwargs):
    local_candidate = os.path.join(base_formats_dir, format_name + ".json")
    if os.path.exists(local_candidate):
        video_format_path = local_candidate
    else:
        video_format_path = folder_paths.get_full_path("VHS_video_formats", format_name)
    with open(video_format_path, "r", encoding="utf-8") as stream:
        video_format = json.load(stream)
    for w in iterate_format(video_format):
        if w[0] not in kwargs:
            if len(w) > 2 and "default" in w[2]:
                default = w[2]["default"]
            else:
                if type(w[1]) is list:
                    default = w[1][0]
                else:
                    default = {"BOOLEAN": False, "INT": 0, "FLOAT": 0, "STRING": ""}[w[1]]
            kwargs[w[0]] = default
            logger.warning(f"Missing input for {w[0]} has been set to {default}")
    wit = iterate_format(video_format, False)
    for w in wit:
        while isinstance(w, list):
            if len(w) == 1:
                w = [Template(x).substitute(**kwargs) for x in w[0]]
                break
            elif isinstance(w[1], dict):
                w = w[1][str(kwargs[w[0]])]
            elif len(w) > 3:
                w = Template(w[3]).substitute(val=kwargs[w[0]])
            else:
                w = str(kwargs[w[0]])
        wit.send(w)
    return video_format


def tensor_to_int(tensor, bits):
    arr = tensor.detach().cpu().numpy() * (2**bits - 1) + 0.5
    return np.clip(arr, 0, (2**bits - 1))


def tensor_to_shorts(tensor):
    return tensor_to_int(tensor, 16).astype(np.uint16)


def tensor_to_bytes(tensor):
    return tensor_to_int(tensor, 8).astype(np.uint8)


def _terminate_proc(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3)
    except Exception:
        try:
            proc.kill()
            proc.wait(timeout=3)
        except Exception:
            pass


def ffmpeg_process(args, video_format, video_metadata, file_path, env):
    res = None
    frame_data = yield
    total_frames_output = 0
    metadata_path = None
    try:
        if video_format.get("save_metadata", "False") != "False":
            temp_dir = folder_paths.get_temp_directory()
            os.makedirs(temp_dir, exist_ok=True)

            def escape_ffmpeg_metadata(key, value):
                value = str(value)
                value = value.replace("\\", "\\\\")
                value = value.replace(";", "\\;")
                value = value.replace("#", "\\#")
                value = value.replace("=", "\\=")
                value = value.replace("\n", "\\\n")
                return f"{key}={value}"

            with tempfile.NamedTemporaryFile(
                mode="w",
                prefix="vhs_meta_",
                suffix=".txt",
                dir=temp_dir,
                delete=False,
                encoding="utf-8",
            ) as f:
                metadata_path = f.name
                f.write(";FFMETADATA1\n")
                if "prompt" in video_metadata:
                    f.write(escape_ffmpeg_metadata("prompt", json.dumps(video_metadata["prompt"])) + "\n")
                if "workflow" in video_metadata:
                    f.write(escape_ffmpeg_metadata("workflow", json.dumps(video_metadata["workflow"])) + "\n")
                for k, v in video_metadata.items():
                    if k not in ["prompt", "workflow"]:
                        f.write(escape_ffmpeg_metadata(k, json.dumps(v)) + "\n")

            m_args = (
                args[:1]
                + ["-i", metadata_path]
                + args[1:]
                + ["-metadata", "creation_time=now", "-movflags", "use_metadata_tags"]
            )
            with subprocess.Popen(
                m_args + [file_path], stderr=subprocess.PIPE, stdin=subprocess.PIPE, env=env
            ) as proc:
                try:
                    while frame_data is not None:
                        proc.stdin.write(frame_data)
                        frame_data = yield
                        total_frames_output += 1
                    proc.stdin.flush()
                    proc.stdin.close()
                    res = proc.stderr.read()
                except BrokenPipeError as e:
                    err = proc.stderr.read()
                    if os.path.exists(file_path):
                        raise RuntimeError(
                            "An error occurred in the ffmpeg subprocess:\n" + err.decode(*ENCODE_ARGS)
                        ) from e
                    print(err.decode(*ENCODE_ARGS), end="", file=sys.stderr)
                    logger.warning("An error occurred when saving with metadata")
                finally:
                    _terminate_proc(proc)
        if res != b"":
            with subprocess.Popen(
                args + [file_path], stderr=subprocess.PIPE, stdin=subprocess.PIPE, env=env
            ) as proc:
                try:
                    while frame_data is not None:
                        proc.stdin.write(frame_data)
                        frame_data = yield
                        total_frames_output += 1
                    proc.stdin.flush()
                    proc.stdin.close()
                    res = proc.stderr.read()
                except BrokenPipeError as e:
                    res = proc.stderr.read()
                    raise RuntimeError(
                        "An error occurred in the ffmpeg subprocess:\n" + res.decode(*ENCODE_ARGS)
                    ) from e
                finally:
                    _terminate_proc(proc)
        yield total_frames_output
        if res and len(res) > 0:
            print(res.decode(*ENCODE_ARGS), end="", file=sys.stderr)
    finally:
        if metadata_path and os.path.exists(metadata_path):
            try:
                os.remove(metadata_path)
            except OSError:
                pass


def gifski_process(args, dimensions, frame_rate, video_format, file_path, env):
    gifski_path = get_gifski_path()
    frame_data = yield
    total_frames_output = 0
    with subprocess.Popen(
        args + video_format["main_pass"] + ["-f", "yuv4mpegpipe", "-"],
        stderr=subprocess.PIPE,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        env=env,
    ) as procff:
        with subprocess.Popen(
            [gifski_path]
            + video_format["gifski_pass"]
            + ["-W", f"{dimensions[0]}", "-H", f"{dimensions[1]}"]
            + ["-r", f"{frame_rate}"]
            + ["-q", "-o", file_path, "-"],
            stderr=subprocess.PIPE,
            stdin=procff.stdout,
            stdout=subprocess.PIPE,
            env=env,
        ) as procgs:
            try:
                while frame_data is not None:
                    procff.stdin.write(frame_data)
                    frame_data = yield
                    total_frames_output += 1
                procff.stdin.flush()
                procff.stdin.close()
                resff = procff.stderr.read()
                resgs = procgs.stderr.read()
                outgs = procgs.stdout.read()
            except BrokenPipeError as e:
                try:
                    procff.stdin.close()
                except Exception:
                    pass
                resff = procff.stderr.read()
                resgs = procgs.stderr.read()
                raise RuntimeError(
                    "An error occurred while creating gifski output\n"
                    "Make sure you are using gifski --version >=1.32.0\nffmpeg: "
                    + resff.decode(*ENCODE_ARGS)
                    + "\ngifski: "
                    + resgs.decode(*ENCODE_ARGS)
                ) from e
            finally:
                _terminate_proc(procff)
                _terminate_proc(procgs)
    yield total_frames_output
    if len(resff) > 0:
        print(resff.decode(*ENCODE_ARGS), end="", file=sys.stderr)
    if len(resgs) > 0:
        print(resgs.decode(*ENCODE_ARGS), end="", file=sys.stderr)
    if len(outgs) > 0:
        print(outgs.decode(*ENCODE_ARGS))


def to_pingpong(inp, expected_frame_bytes=0, expected_frames=0):
    if not hasattr(inp, "__getitem__"):
        if expected_frame_bytes > 0 and expected_frames > 0:
            check_allocation(
                checked_mul(expected_frames, expected_frame_bytes),
                torch.device("cpu"),
                "VHS VideoCombine pingpong buffer",
            )
        inp = list(inp)
    yield from inp
    for i in range(len(inp) - 2, 0, -1):
        yield inp[i]


class VideoCombine:
    @classmethod
    def INPUT_TYPES(s):
        ffmpeg_formats, format_widgets = get_video_formats()
        format_widgets["image/webp"] = [["lossless", "BOOLEAN", {"default": True}]]
        return {
            "required": {
                "images": (imageOrLatent,),
                "frame_rate": (floatOrInt, {"default": 8, "min": 1, "step": 1}),
                "loop_count": ("INT", {"default": 0, "min": 0, "max": 100, "step": 1}),
                "filename_prefix": ("STRING", {"default": "AnimateDiff"}),
                "format": (["image/gif", "image/webp"] + ffmpeg_formats, {"formats": format_widgets}),
                "pingpong": ("BOOLEAN", {"default": False}),
                "save_output": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "audio": ("AUDIO",),
                "meta_batch": ("VHS_BatchManager",),
                "vae": ("VAE",),
            },
            "hidden": ContainsAll(
                {
                    "prompt": "PROMPT",
                    "extra_pnginfo": "EXTRA_PNGINFO",
                    "unique_id": "UNIQUE_ID",
                }
            ),
        }

    RETURN_TYPES = ("VHS_FILENAMES",)
    RETURN_NAMES = ("Filenames",)
    OUTPUT_NODE = True
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    FUNCTION = "combine_video"

    def combine_video(
        self,
        frame_rate: int,
        loop_count: int,
        images=None,
        latents=None,
        filename_prefix="AnimateDiff",
        format="image/gif",
        pingpong=False,
        save_output=True,
        prompt=None,
        extra_pnginfo=None,
        audio=None,
        unique_id=None,
        manual_format_widgets=None,
        meta_batch=None,
        vae=None,
        **kwargs,
    ):
        if latents is not None:
            images = latents
        if images is None:
            return ((save_output, []),)
        if vae is not None:
            if isinstance(images, dict):
                images = images["samples"]
            else:
                vae = None

        if isinstance(images, torch.Tensor) and images.size(0) == 0:
            return ((save_output, []),)
        num_frames = len(images)
        pbar = ProgressBar(num_frames)
        if vae is not None:
            downscale_ratio = getattr(vae, "downscale_ratio", 8)
            width = images.size(-1) * downscale_ratio
            height = images.size(-2) * downscale_ratio
            per_frame_bytes = checked_mul(height, width, 3, 4)
            frames_per_batch = min(
                max(1, (256 * 1024 * 1024) // max(1, per_frame_bytes)),
                (1920 * 1080 * 16) // max(1, width * height) or 1,
            )

            def batched_it(it, n):
                while batch := tuple(itertools.islice(it, n)):
                    yield batch

            def batched_decode(imgs, vae_obj, fpb):
                for batch in batched_it(iter(imgs), fpb):
                    image_batch = torch.stack(batch, dim=0)
                    yield from vae_obj.decode(image_batch)

            images = batched_decode(images, vae, frames_per_batch)
            first_image = next(images)
            images = itertools.chain([first_image], images)
            while len(first_image.shape) > 3:
                first_image = first_image[0]
        else:
            first_image = images[0]
            if not pingpong:
                images = iter(images)

        output_dir = (
            folder_paths.get_output_directory() if save_output else folder_paths.get_temp_directory()
        )
        (full_output_folder, filename, _, subfolder, _) = folder_paths.get_save_image_path(
            filename_prefix, output_dir
        )
        output_files = []

        metadata = PngInfo()
        video_metadata = {}
        if prompt is not None:
            metadata.add_text("prompt", json.dumps(prompt))
            video_metadata["prompt"] = prompt
        if extra_pnginfo is not None:
            for x in extra_pnginfo:
                metadata.add_text(x, json.dumps(extra_pnginfo[x]))
                video_metadata[x] = extra_pnginfo[x]
            extra_options = extra_pnginfo.get("workflow", {}).get("extra", {})
        else:
            extra_options = {}
        metadata.add_text("CreationTime", datetime.datetime.now().isoformat(" ")[:19])

        if meta_batch is not None and unique_id in meta_batch.outputs:
            (counter, output_process) = meta_batch.outputs[unique_id]
        else:
            max_counter = 0
            matcher = re.compile(f"{re.escape(filename)}_(\\d+)\\D*\\..+", re.IGNORECASE)
            if os.path.isdir(full_output_folder):
                for existing_file in os.listdir(full_output_folder):
                    match = matcher.fullmatch(existing_file)
                    if match:
                        file_counter = int(match.group(1))
                        if file_counter > max_counter:
                            max_counter = file_counter
            counter = max_counter + 1
            output_process = None

        first_image_file = f"{filename}_{counter:05}.png"
        file_path = os.path.join(full_output_folder, first_image_file)
        if extra_options.get("VHS_MetadataImage", True) != False:
            Image.fromarray(tensor_to_bytes(first_image)).save(
                file_path, pnginfo=metadata, compress_level=4
            )
        output_files.append(file_path)

        format_type, format_ext = format.split("/")
        frame_h, frame_w, frame_c = int(first_image.shape[0]), int(first_image.shape[1]), int(first_image.shape[-1])
        if format_type == "image":
            if meta_batch is not None:
                raise RuntimeError("Pillow('image/') formats are not compatible with batched output")
            effective_frames = num_frames + max(0, num_frames - 2) if pingpong else num_frames
            # Pillow animated save holds quantized/raw frames in CPU RAM
            check_allocation(
                checked_mul(effective_frames, frame_h, frame_w, frame_c, 2),
                torch.device("cpu"),
                f"VHS VideoCombine ({format})",
            )
            image_kwargs = {}
            if format_ext == "gif":
                image_kwargs["disposal"] = 2
            if format_ext == "webp":
                exif = Image.Exif()
                exif[ExifTags.IFD.Exif] = {36867: datetime.datetime.now().isoformat(" ")[:19]}
                image_kwargs["exif"] = exif
                image_kwargs["lossless"] = kwargs.get("lossless", True)
            file = f"{filename}_{counter:05}.{format_ext}"
            file_path = os.path.join(full_output_folder, file)
            if pingpong:
                images = to_pingpong(images, checked_mul(frame_h, frame_w, frame_c, 4), num_frames)

            def frames_gen(imgs):
                for i in imgs:
                    pbar.update(1)
                    yield Image.fromarray(tensor_to_bytes(i))

            frames = frames_gen(images)
            next(frames).save(
                file_path,
                format=format_ext.upper(),
                save_all=True,
                append_images=frames,
                duration=round(1000 / frame_rate),
                loop=loop_count,
                compress_level=4,
                **image_kwargs,
            )
            output_files.append(file_path)
        else:
            ffmpeg_path = get_ffmpeg_path()
            use_pyav = ffmpeg_path is None

            if manual_format_widgets is not None:
                logger.warning("Format args can now be passed directly. The manual_format_widgets argument is now deprecated")
                kwargs.update(manual_format_widgets)

            has_alpha = frame_c == 4
            kwargs["has_alpha"] = has_alpha
            video_format = apply_format_widgets(format_ext, kwargs)
            dim_alignment = video_format.get("dim_alignment", 2)
            if (frame_w % dim_alignment) or (frame_h % dim_alignment):
                to_pad = (-frame_w % dim_alignment, -frame_h % dim_alignment)
                padding = (
                    to_pad[0] // 2,
                    to_pad[0] - to_pad[0] // 2,
                    to_pad[1] // 2,
                    to_pad[1] - to_pad[1] // 2,
                )
                padfunc = torch.nn.ReplicationPad2d(padding)

                def pad(image):
                    image = image.permute((2, 0, 1))
                    padded = padfunc(image.to(dtype=torch.float32))
                    return padded.permute((1, 2, 0))

                images = map(pad, images)
                dimensions = (frame_w + to_pad[0], frame_h + to_pad[1])
                logger.warning("Output images were not of valid resolution and have had padding applied")
            else:
                dimensions = (frame_w, frame_h)

            if pingpong:
                if meta_batch is not None:
                    logger.error("pingpong is incompatible with batched output")
                images = to_pingpong(images, checked_mul(dimensions[1], dimensions[0], frame_c, 4), num_frames)
                if num_frames > 2:
                    num_frames += num_frames - 2
                    pbar.total = num_frames

            if loop_count > 0:
                loop_args = ["-vf", "loop=loop=" + str(loop_count) + ":size=" + str(num_frames)]
            else:
                loop_args = []

            is_16bit = video_format.get("input_color_depth", "8bit") == "16bit"
            bytes_per_channel = 2 if is_16bit else 1
            if is_16bit:
                images = map(tensor_to_shorts, images)
                i_pix_fmt = "rgba64" if has_alpha else "rgb48"
            else:
                images = map(tensor_to_bytes, images)
                i_pix_fmt = "rgba" if has_alpha else "rgb24"

            file = f"{filename}_{counter:05}.{video_format['extension']}"
            file_path = os.path.join(full_output_folder, file)
            bitrate_arg = []
            bitrate = video_format.get("bitrate")
            if bitrate is not None:
                bitrate_arg = [
                    "-b:v",
                    str(bitrate) + "M" if video_format.get("megabit") == "True" else str(bitrate) + "K",
                ]
            images = map(lambda x: x.tobytes(), images)
            env = os.environ.copy()
            if "environment" in video_format:
                env.update(video_format["environment"])

            if not use_pyav:
                args = [
                    ffmpeg_path,
                    "-v",
                    "error",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    i_pix_fmt,
                    "-color_range",
                    "pc",
                    "-colorspace",
                    "rgb",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    video_format.get("fake_trc", "iec61966-2-1"),
                    "-s",
                    f"{dimensions[0]}x{dimensions[1]}",
                    "-r",
                    str(frame_rate),
                    "-i",
                    "-",
                ] + loop_args

                if "pre_pass" in video_format:
                    if meta_batch is not None:
                        raise RuntimeError("Formats which require a pre_pass are incompatible with Batch Manager.")
                    prepass_bytes = checked_mul(
                        num_frames, dimensions[0], dimensions[1], frame_c, bytes_per_channel, 2
                    )
                    check_allocation(prepass_bytes, torch.device("cpu"), "VHS VideoCombine pre_pass buffer")
                    images = [b"".join(images)]
                    os.makedirs(folder_paths.get_temp_directory(), exist_ok=True)
                    in_args_len = args.index("-i") + 2
                    pre_pass_args = args[:in_args_len] + video_format["pre_pass"]
                    merge_filter_args(pre_pass_args)
                    try:
                        subprocess.run(pre_pass_args, input=images[0], env=env, capture_output=True, check=True)
                    except subprocess.CalledProcessError as e:
                        raise RuntimeError(
                            "An error occurred in the ffmpeg prepass:\n" + e.stderr.decode(*ENCODE_ARGS)
                        ) from e

                if "inputs_main_pass" in video_format:
                    in_args_len = args.index("-i") + 2
                    args = args[:in_args_len] + video_format["inputs_main_pass"] + args[in_args_len:]

            if output_process is None:
                if use_pyav:
                    from ._pyav_backend import av_video_process

                    output_process = av_video_process(
                        format_ext=format_ext,
                        video_format=video_format,
                        video_metadata=video_metadata,
                        file_path=file_path,
                        dimensions=dimensions,
                        frame_rate=frame_rate,
                        loop_count=loop_count,
                        is_16bit=is_16bit,
                        has_alpha=has_alpha,
                    )
                elif "gifski_pass" in video_format:
                    format = "image/gif"
                    output_process = gifski_process(args, dimensions, frame_rate, video_format, file_path, env)
                    audio = None
                else:
                    args += video_format["main_pass"] + bitrate_arg
                    merge_filter_args(args)
                    output_process = ffmpeg_process(args, video_format, video_metadata, file_path, env)
                output_process.send(None)
                if meta_batch is not None:
                    meta_batch.outputs[unique_id] = (counter, output_process)

            total_frames_output = num_frames
            try:
                for image in images:
                    pbar.update(1)
                    output_process.send(image)
            except BaseException:
                try:
                    output_process.close()
                except Exception:
                    pass
                if meta_batch is not None:
                    meta_batch.outputs.pop(unique_id, None)
                raise

            if meta_batch is not None:
                requeue_workflow((meta_batch.unique_id, not meta_batch.has_closed_inputs))
            if meta_batch is None or meta_batch.has_closed_inputs:
                try:
                    total_frames_output = output_process.send(None)
                    output_process.send(None)
                except StopIteration:
                    pass
                finally:
                    output_process.close()
                if meta_batch is not None:
                    meta_batch.outputs.pop(unique_id, None)
                    if len(meta_batch.outputs) == 0:
                        meta_batch.reset()
            else:
                return {"ui": {"unfinished_batch": [True]}, "result": ((save_output, []),)}

            output_files.append(file_path)

            a_waveform = None
            if audio is not None:
                try:
                    a_waveform = audio["waveform"]
                except Exception:
                    pass
            if a_waveform is not None and a_waveform.numel() > 0:
                output_file_with_audio = f"{filename}_{counter:05}-audio.{video_format['extension']}"
                output_file_with_audio_path = os.path.join(full_output_folder, output_file_with_audio)
                if use_pyav:
                    from ._pyav_backend import av_mux_audio

                    av_mux_audio(
                        file_path,
                        audio,
                        video_format,
                        frame_rate,
                        total_frames_output,
                        output_file_with_audio_path,
                    )
                else:
                    if "audio_pass" not in video_format:
                        logger.warning("Selected video format does not have explicit audio support")
                        video_format["audio_pass"] = ["-c:a", "libopus"]

                    channels = a_waveform.size(1)
                    min_audio_dur = total_frames_output / frame_rate + 1
                    if video_format.get("trim_to_audio", "False") != "False":
                        apad = []
                    else:
                        apad = ["-af", "apad=whole_dur=" + str(min_audio_dur)]
                    mux_args = (
                        [
                            ffmpeg_path,
                            "-v",
                            "error",
                            "-n",
                            "-i",
                            file_path,
                            "-ar",
                            str(audio["sample_rate"]),
                            "-ac",
                            str(channels),
                            "-f",
                            "f32le",
                            "-i",
                            "-",
                            "-c:v",
                            "copy",
                        ]
                        + video_format["audio_pass"]
                        + apad
                        + ["-shortest", output_file_with_audio_path]
                    )

                    check_allocation(
                        checked_mul(tensor_bytes(a_waveform), 2),
                        torch.device("cpu"),
                        "VHS VideoCombine audio mux",
                    )
                    audio_data = (
                        a_waveform.squeeze(0).transpose(0, 1).detach().to(device="cpu", dtype=torch.float32).contiguous().numpy().tobytes()
                    )
                    merge_filter_args(mux_args, "-af")
                    try:
                        res = subprocess.run(mux_args, input=audio_data, env=env, capture_output=True, check=True)
                    except subprocess.CalledProcessError as e:
                        raise RuntimeError(
                            "An error occurred in the ffmpeg subprocess:\n" + e.stderr.decode(*ENCODE_ARGS)
                        ) from e
                    if res.stderr:
                        print(res.stderr.decode(*ENCODE_ARGS), end="", file=sys.stderr)
                output_files.append(output_file_with_audio_path)
                file = output_file_with_audio

        if extra_options.get("VHS_KeepIntermediate", True) == False:
            for intermediate in output_files[1:-1]:
                if os.path.exists(intermediate):
                    os.remove(intermediate)
        preview = {
            "filename": file,
            "subfolder": subfolder,
            "type": "output" if save_output else "temp",
            "format": format,
            "frame_rate": frame_rate,
            "workflow": first_image_file,
            "fullpath": output_files[-1],
        }
        if num_frames == 1 and "png" in format and "%03d" in file:
            preview["format"] = "image/png"
            preview["filename"] = file.replace("%03d", "001")
        return {"ui": {"gifs": [preview]}, "result": ((save_output, output_files),)}


class LoadAudio:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "audio_file": (
                    "STRING",
                    {"default": "input/", "vhs_path_extensions": ["wav", "mp3", "ogg", "m4a", "flac"]},
                ),
            },
            "optional": {
                "seek_seconds": ("FLOAT", {"default": 0, "min": 0, "widgetType": "VHSTIMESTAMP"}),
                "duration": (
                    "FLOAT",
                    {"default": 0, "min": 0, "max": 10000000, "step": 0.01, "widgetType": "VHSTIMESTAMP"},
                ),
            },
        }

    RETURN_TYPES = ("AUDIO", "FLOAT")
    RETURN_NAMES = ("audio", "duration")
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/audio"
    FUNCTION = "load_audio"

    def load_audio(self, audio_file, seek_seconds=0, duration=0):
        audio_file = strip_path(audio_file)
        if audio_file is None or validate_path(audio_file) != True:
            raise ValueError("audio_file is not a valid path: " + str(audio_file))
        if is_url(audio_file):
            audio_file = try_download_video(audio_file) or audio_file
        audio = get_audio(audio_file, start_time=seek_seconds, duration=duration)
        loaded_duration = audio["waveform"].size(2) / audio["sample_rate"]
        return (audio, loaded_duration)

    @classmethod
    def IS_CHANGED(s, audio_file, **kwargs):
        return hash_path(audio_file)

    @classmethod
    def VALIDATE_INPUTS(s, audio_file, **kwargs):
        return validate_path(audio_file, allow_none=True)


class LoadAudioUpload:
    @classmethod
    def INPUT_TYPES(s):
        input_dir = folder_paths.get_input_directory()
        files = []
        if os.path.isdir(input_dir):
            for f in os.listdir(input_dir):
                if os.path.isfile(os.path.join(input_dir, f)):
                    file_parts = f.split(".")
                    if len(file_parts) > 1 and (file_parts[-1].lower() in audio_extensions):
                        files.append(f)
        return {
            "required": {"audio": (sorted(files),)},
            "optional": {
                "start_time": (
                    "FLOAT",
                    {"default": 0, "min": 0, "max": 10000000, "step": 0.01, "widgetType": "VHSTIMESTAMP"},
                ),
                "duration": (
                    "FLOAT",
                    {"default": 0, "min": 0, "max": 10000000, "step": 0.01, "widgetType": "VHSTIMESTAMP"},
                ),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/audio"
    RETURN_TYPES = ("AUDIO", "FLOAT")
    RETURN_NAMES = ("audio", "duration")
    FUNCTION = "load_audio"

    def load_audio(self, start_time=0, duration=0, **kwargs):
        audio_file = folder_paths.get_annotated_filepath(strip_path(kwargs["audio"]))
        if audio_file is None or validate_path(audio_file) != True:
            raise ValueError("audio_file is not a valid path: " + str(audio_file))
        audio = get_audio(audio_file, start_time, duration)
        loaded_duration = audio["waveform"].size(2) / audio["sample_rate"]
        return (audio, loaded_duration)

    @classmethod
    def IS_CHANGED(s, audio, **kwargs):
        audio_file = folder_paths.get_annotated_filepath(strip_path(audio))
        return hash_path(audio_file)

    @classmethod
    def VALIDATE_INPUTS(s, audio, **kwargs):
        audio_file = folder_paths.get_annotated_filepath(strip_path(audio))
        return validate_path(audio_file, allow_none=True)


class AudioToVHSAudio:
    """Legacy method for external nodes that utilized VHS_AUDIO."""

    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"audio": ("AUDIO",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/audio"
    RETURN_TYPES = ("VHS_AUDIO",)
    RETURN_NAMES = ("vhs_audio",)
    FUNCTION = "convert_audio"

    def convert_audio(self, audio):
        ffmpeg_path = get_ffmpeg_path()
        if ffmpeg_path is None:
            from ._pyav_backend import av_audio_to_wav_bytes

            wav_bytes = av_audio_to_wav_bytes(audio)
            return (lambda: wav_bytes,)
        wf = audio["waveform"]
        check_allocation(checked_mul(tensor_bytes(wf), 2), torch.device("cpu"), "VHS AudioToVHSAudio")
        ar = str(audio["sample_rate"])
        ac = str(wf.size(1))
        mux_args = [ffmpeg_path, "-f", "f32le", "-ar", ar, "-ac", ac, "-i", "-", "-f", "wav", "-"]
        audio_data = (
            wf.squeeze(0).transpose(0, 1).detach().to(device="cpu", dtype=torch.float32).contiguous().numpy().tobytes()
        )
        try:
            res = subprocess.run(mux_args, input=audio_data, capture_output=True, check=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "An error occurred in the ffmpeg subprocess:\n" + e.stderr.decode(*ENCODE_ARGS)
            ) from e
        if res.stderr:
            print(res.stderr.decode(*ENCODE_ARGS), end="", file=sys.stderr)
        return (lambda: res.stdout,)


class VHSAudioToAudio:
    """Legacy method for external nodes that utilized VHS_AUDIO."""

    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"vhs_audio": ("VHS_AUDIO",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/audio"
    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "convert_audio"

    def convert_audio(self, vhs_audio):
        raw = vhs_audio() if vhs_audio else None
        if not raw:
            raise ValueError("audio input is not valid")
        ffmpeg_path = get_ffmpeg_path()
        if ffmpeg_path is None:
            from ._pyav_backend import av_wav_bytes_to_audio

            return (av_wav_bytes_to_audio(raw),)
        check_allocation(checked_mul(len(raw), 4), torch.device("cpu"), "VHS VHSAudioToAudio")
        args = [ffmpeg_path, "-i", "-"]
        try:
            res = subprocess.run(args + ["-f", "f32le", "-"], input=raw, capture_output=True, check=True)
            check_allocation(checked_mul(len(res.stdout), 2), torch.device("cpu"), "VHS VHSAudioToAudio PCM")
            buf = bytearray(res.stdout)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                "An error occurred in the ffmpeg subprocess:\n" + e.stderr.decode(*ENCODE_ARGS)
            ) from e
        match = re.search(r", (\d+) Hz, ([^,]+), ", res.stderr.decode(*ENCODE_ARGS))
        if match:
            ar = int(match.group(1))
            ac = _parse_audio_channels(match.group(2))
        else:
            ar = 44100
            ac = 2
        frame_bytes = 4 * ac
        usable = (len(buf) // frame_bytes) * frame_bytes
        if usable == 0:
            audio = torch.zeros((1, ac, 0), dtype=torch.float32)
        else:
            if usable != len(buf):
                del buf[usable:]
            audio = torch.frombuffer(buf, dtype=torch.float32).reshape((-1, ac)).transpose(0, 1).unsqueeze(0).contiguous()
        return ({"waveform": audio, "sample_rate": ar},)


class PruneOutputs:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "filenames": ("VHS_FILENAMES",),
                "options": (["Intermediate", "Intermediate and Utility"],),
            }
        }

    RETURN_TYPES = ()
    OUTPUT_NODE = True
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    FUNCTION = "prune_outputs"

    def prune_outputs(self, filenames, options):
        if len(filenames[1]) == 0:
            return ()
        assert 2 <= len(filenames[1]) <= 3
        delete_list = []
        if options in ["Intermediate", "Intermediate and Utility", "All"]:
            delete_list += filenames[1][1:-1]
        if options in ["Intermediate and Utility", "All"]:
            delete_list.append(filenames[1][0])
        if options in ["All"]:
            delete_list.append(filenames[1][-1])

        output_dirs = [folder_paths.get_output_directory(), folder_paths.get_temp_directory()]
        for file in delete_list:
            if (
                os.path.commonpath([output_dirs[0], file]) != output_dirs[0]
                and os.path.commonpath([output_dirs[1], file]) != output_dirs[1]
            ):
                raise ValueError("Tried to prune output from invalid directory: " + file)
            if os.path.exists(file):
                os.remove(file)
        return ()


class BatchManager:
    def __init__(self, frames_per_batch=-1):
        self.frames_per_batch = frames_per_batch
        self.inputs = {}
        self.outputs = {}
        self.unique_id = None
        self.has_closed_inputs = False
        self.total_frames = float("inf")

    def reset(self):
        self.close_inputs()
        for key in list(self.outputs.keys()):
            gen = self.outputs[key][-1]
            if getattr(gen, "gi_suspended", False):
                try:
                    gen.send(None)
                except StopIteration:
                    pass
                finally:
                    gen.close()
        self.__init__(self.frames_per_batch)

    def has_open_inputs(self):
        return len(self.inputs) > 0

    def close_inputs(self):
        for key in list(self.inputs.keys()):
            gen = self.inputs[key][0]
            if getattr(gen, "gi_suspended", False):
                try:
                    gen.send(1)
                except StopIteration:
                    pass
                finally:
                    gen.close()
        self.inputs = {}

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "frames_per_batch": ("INT", {"default": 16, "min": 1, "max": BIGMAX, "step": 1})
            },
            "hidden": {
                "prompt": "PROMPT",
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("VHS_BatchManager",)
    RETURN_NAMES = ("meta_batch",)
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    FUNCTION = "update_batch"

    def update_batch(self, frames_per_batch, prompt=None, unique_id=None):
        if unique_id is not None and prompt is not None:
            requeue = prompt[unique_id]["inputs"].get("requeue", 0)
        else:
            requeue = 0
        if requeue == 0:
            self.reset()
            self.frames_per_batch = frames_per_batch
            self.unique_id = unique_id
        else:
            num_batches = (self.total_frames + self.frames_per_batch - 1) // frames_per_batch
            print(f"Meta-Batch {requeue}/{num_batches}")
        return (self,)


class VideoInfo:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"video_info": ("VHS_VIDEOINFO",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = ("FLOAT", "INT", "FLOAT", "INT", "INT", "FLOAT", "INT", "FLOAT", "INT", "INT")
    RETURN_NAMES = (
        "source_fps🟨",
        "source_frame_count🟨",
        "source_duration🟨",
        "source_width🟨",
        "source_height🟨",
        "loaded_fps🟦",
        "loaded_frame_count🟦",
        "loaded_duration🟦",
        "loaded_width🟦",
        "loaded_height🟦",
    )
    FUNCTION = "get_video_info"

    def get_video_info(self, video_info):
        keys = ["fps", "frame_count", "duration", "width", "height"]
        source_info = [video_info[f"source_{k}"] for k in keys]
        loaded_info = [video_info[f"loaded_{k}"] for k in keys]
        return (*source_info, *loaded_info)


class VideoInfoSource:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"video_info": ("VHS_VIDEOINFO",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = ("FLOAT", "INT", "FLOAT", "INT", "INT")
    RETURN_NAMES = ("fps🟨", "frame_count🟨", "duration🟨", "width🟨", "height🟨")
    FUNCTION = "get_video_info"

    def get_video_info(self, video_info):
        keys = ["fps", "frame_count", "duration", "width", "height"]
        return tuple(video_info[f"source_{k}"] for k in keys)


class VideoInfoLoaded:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"video_info": ("VHS_VIDEOINFO",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    RETURN_TYPES = ("FLOAT", "INT", "FLOAT", "INT", "INT")
    RETURN_NAMES = ("fps🟦", "frame_count🟦", "duration🟦", "width🟦", "height🟦")
    FUNCTION = "get_video_info"

    def get_video_info(self, video_info):
        keys = ["fps", "frame_count", "duration", "width", "height"]
        return tuple(video_info[f"loaded_{k}"] for k in keys)


class SelectFilename:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "filenames": ("VHS_FILENAMES",),
                "index": ("INT", {"default": -1, "step": 1, "min": -1}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("Filename",)
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    FUNCTION = "select_filename"

    def select_filename(self, filenames, index):
        return (filenames[1][index],)


class Unbatch(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        template = IO.MatchType.Template("type")
        return IO.Schema(
            node_id="VHS_Unbatch",
            display_name="Unbatch 🎥🅥🅗🅢",
            category="Video Helper Suite 🎥🅥🅗🅢",
            is_input_list=True,
            inputs=[IO.MatchType.Input("batched", template=template)],
            outputs=[IO.MatchType.Output(template=template, display_name="unbatched")],
        )

    @classmethod
    async def execute(cls, batched):
        if isinstance(batched[0], torch.Tensor):
            req = sum(tensor_bytes(t) for t in batched)
            check_allocation(req, batched[0].device, "VHS Unbatch tensor")
            return (torch.cat(batched),)
        if isinstance(batched[0], dict):
            out = batched[0].copy()
            if "samples" in out:
                tensors = [x["samples"] for x in batched]
                check_allocation(sum(tensor_bytes(t) for t in tensors), tensors[0].device, "VHS Unbatch latents")
                out["samples"] = torch.cat(tensors)
            if "waveform" in out:
                tensors = [x["waveform"] for x in batched]
                check_allocation(sum(tensor_bytes(t) for t in tensors), tensors[0].device, "VHS Unbatch audio")
                out["waveform"] = torch.cat(tensors)
            out.pop("batch_index", None)
            return (out,)
        return (functools.reduce(lambda x, y: x + y, batched),)


class SelectLatest:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "filename_prefix": (
                    "STRING",
                    {"default": "output/AnimateDiff", "vhs_path_extensions": []},
                ),
                "filename_postfix": ("STRING", {"placeholder": ".webm"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("Filename",)
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"
    FUNCTION = "select_latest"
    EXPERIMENTAL = True

    def select_latest(self, filename_prefix, filename_postfix):
        assert False, "Not Reachable"


NODE_CLASS_MAPPINGS = {
    "VHS_VideoCombine": VideoCombine,
    "VHS_LoadVideo": LoadVideoUpload,
    "VHS_LoadVideoPath": LoadVideoPath,
    "VHS_LoadVideoFFmpeg": LoadVideoFFmpegUpload,
    "VHS_LoadVideoFFmpegPath": LoadVideoFFmpegPath,
    "VHS_LoadImagePath": LoadImagePath,
    "VHS_LoadImages": LoadImagesFromDirectoryUpload,
    "VHS_LoadImagesPath": LoadImagesFromDirectoryPath,
    "VHS_LoadAudio": LoadAudio,
    "VHS_LoadAudioUpload": LoadAudioUpload,
    "VHS_AudioToVHSAudio": AudioToVHSAudio,
    "VHS_VHSAudioToAudio": VHSAudioToAudio,
    "VHS_PruneOutputs": PruneOutputs,
    "VHS_BatchManager": BatchManager,
    "VHS_VideoInfo": VideoInfo,
    "VHS_VideoInfoSource": VideoInfoSource,
    "VHS_VideoInfoLoaded": VideoInfoLoaded,
    "VHS_SelectFilename": SelectFilename,
    # Batched Nodes
    "VHS_VAEEncodeBatched": VAEEncodeBatched,
    "VHS_VAEDecodeBatched": VAEDecodeBatched,
    # Latent and Image nodes
    "VHS_SplitLatents": SplitLatents,
    "VHS_SplitImages": SplitImages,
    "VHS_SplitMasks": SplitMasks,
    "VHS_MergeLatents": MergeLatents,
    "VHS_MergeImages": MergeImages,
    "VHS_MergeMasks": MergeMasks,
    "VHS_GetLatentCount": GetLatentCount,
    "VHS_GetImageCount": GetImageCount,
    "VHS_GetMaskCount": GetMaskCount,
    "VHS_DuplicateLatents": RepeatLatents,
    "VHS_DuplicateImages": RepeatImages,
    "VHS_DuplicateMasks": RepeatMasks,
    "VHS_SelectEveryNthLatent": SelectEveryNthLatent,
    "VHS_SelectEveryNthImage": SelectEveryNthImage,
    "VHS_SelectEveryNthMask": SelectEveryNthMask,
    "VHS_SelectLatents": SelectLatents,
    "VHS_SelectImages": SelectImages,
    "VHS_SelectMasks": SelectMasks,
    "VHS_Unbatch": Unbatch,
    "VHS_SelectLatest": SelectLatest,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VHS_VideoCombine": "Video Combine 🎥🅥🅗🅢",
    "VHS_LoadVideo": "Load Video (Upload) 🎥🅥🅗🅢",
    "VHS_LoadVideoPath": "Load Video (Path) 🎥🅥🅗🅢",
    "VHS_LoadVideoFFmpeg": "Load Video FFmpeg (Upload) 🎥🅥🅗🅢",
    "VHS_LoadVideoFFmpegPath": "Load Video FFmpeg (Path) 🎥🅥🅗🅢",
    "VHS_LoadImagePath": "Load Image (Path) 🎥🅥🅗🅢",
    "VHS_LoadImages": "Load Images (Upload) 🎥🅥🅗🅢",
    "VHS_LoadImagesPath": "Load Images (Path) 🎥🅥🅗🅢",
    "VHS_LoadAudio": "Load Audio (Path)🎥🅥🅗🅢",
    "VHS_LoadAudioUpload": "Load Audio (Upload)🎥🅥🅗🅢",
    "VHS_AudioToVHSAudio": "Audio to legacy VHS_AUDIO🎥🅥🅗🅢",
    "VHS_VHSAudioToAudio": "Legacy VHS_AUDIO to Audio🎥🅥🅗🅢",
    "VHS_PruneOutputs": "Prune Outputs 🎥🅥🅗🅢",
    "VHS_BatchManager": "Meta Batch Manager 🎥🅥🅗🅢",
    "VHS_VideoInfo": "Video Info 🎥🅥🅗🅢",
    "VHS_VideoInfoSource": "Video Info (Source) 🎥🅥🅗🅢",
    "VHS_VideoInfoLoaded": "Video Info (Loaded) 🎥🅥🅗🅢",
    "VHS_SelectFilename": "Select Filename 🎥🅥🅗🅢",
    # Batched Nodes
    "VHS_VAEEncodeBatched": "VAE Encode Batched 🎥🅥🅗🅢",
    "VHS_VAEDecodeBatched": "VAE Decode Batched 🎥🅥🅗🅢",
    # Latent and Image nodes
    "VHS_SplitLatents": "Split Latents 🎥🅥🅗🅢",
    "VHS_SplitImages": "Split Images 🎥🅥🅗🅢",
    "VHS_SplitMasks": "Split Masks 🎥🅥🅗🅢",
    "VHS_MergeLatents": "Merge Latents 🎥🅥🅗🅢",
    "VHS_MergeImages": "Merge Images 🎥🅥🅗🅢",
    "VHS_MergeMasks": "Merge Masks 🎥🅥🅗🅢",
    "VHS_GetLatentCount": "Get Latent Count 🎥🅥🅗🅢",
    "VHS_GetImageCount": "Get Image Count 🎥🅥🅗🅢",
    "VHS_GetMaskCount": "Get Mask Count 🎥🅥🅗🅢",
    "VHS_DuplicateLatents": "Repeat Latents 🎥🅥🅗🅢",
    "VHS_DuplicateImages": "Repeat Images 🎥🅥🅗🅢",
    "VHS_DuplicateMasks": "Repeat Masks 🎥🅥🅗🅢",
    "VHS_SelectEveryNthLatent": "Select Every Nth Latent 🎥🅥🅗🅢",
    "VHS_SelectEveryNthImage": "Select Every Nth Image 🎥🅥🅗🅢",
    "VHS_SelectEveryNthMask": "Select Every Nth Mask 🎥🅥🅗🅢",
    "VHS_SelectLatents": "Select Latents 🎥🅥🅗🅢",
    "VHS_SelectImages": "Select Images 🎥🅥🅗🅢",
    "VHS_SelectMasks": "Select Masks 🎥🅥🅗🅢",
    "VHS_Unbatch": "Unbatch 🎥🅥🅗🅢",
    "VHS_SelectLatest": "Select Latest 🎥🅥🅗🅢",
}
