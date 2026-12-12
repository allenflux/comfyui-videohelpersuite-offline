"""In-process PyAV (`av`) media backend for offline ComfyUI environments.

Used automatically when optional external `cv2` or system `ffmpeg` CLI binaries
are absent from the target container image (ComfyUI's base image ships PyAV).
Imported lazily at execution time so ComfyUI startup remains lightweight.
"""

from fractions import Fraction
import io
import math
import os
import json

import av
import numpy as np
from PIL import Image, ImageOps
import torch

from comfy.utils import ProgressBar, common_upscale
from .._offline_memory import check_allocation, checked_mul, tensor_bytes
from .logger import logger

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def _target_size(width, height, custom_width, custom_height, downscale_ratio=8):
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


def _resize_frame_hwc(arr: np.ndarray, new_w: int, new_h: int) -> np.ndarray:
    if arr.shape[1] == new_w and arr.shape[0] == new_h:
        return arr
    t = torch.from_numpy(arr).movedim(-1, 0).unsqueeze(0)
    t = common_upscale(t, new_w, new_h, "lanczos", "center")
    return t.squeeze(0).movedim(0, -1).numpy()


def av_cv_frame_generator(
    video,
    force_rate,
    frame_load_cap,
    skip_first_frames,
    select_every_nth,
    meta_batch=None,
    unique_id=None,
):
    """PyAV-backed equivalent of `cv_frame_generator` yielding (H, W, 3) float32 RGB frames."""
    container = av.open(video)
    try:
        if not container.streams.video:
            raise ValueError(f"{video} contains no video streams.")
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"

        fps = float(stream.average_rate or stream.guessed_rate or 0)
        if not math.isfinite(fps) or fps <= 0:
            fps = 1.0
        width = int(stream.codec_context.width or 0)
        height = int(stream.codec_context.height or 0)

        if container.duration is not None and container.duration > 0:
            duration = float(container.duration / av.time_base)
        elif stream.duration is not None and stream.time_base is not None:
            duration = float(stream.duration * stream.time_base)
        else:
            duration = 0.0

        total_frames = int(stream.frames or 0)
        if total_frames <= 0 and duration > 0:
            total_frames = max(1, int(round(duration * fps)))

        frame_iter = container.decode(stream)
        first_decoded = None
        if width <= 0 or height <= 0:
            try:
                first_decoded = next(frame_iter)
            except StopIteration as e:
                raise ValueError(f"{video} could not decode any frames.") from e
            width, height = first_decoded.width, first_decoded.height

        base_frame_time = 1.0 / fps
        target_frame_time = base_frame_time if force_rate == 0 else (1.0 / force_rate)

        if total_frames > 0:
            yieldable_frames = int(total_frames / fps * force_rate) if force_rate != 0 else total_frames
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
        total_frame_count = 0
        total_frames_evaluated = -1
        frames_added = 0
        prev_frame = None
        time_offset = target_frame_time

        def _raw_frames():
            if first_decoded is not None:
                yield first_decoded
            yield from frame_iter

        raw_it = _raw_frames()
        current_av_frame = None
        exhausted = False
        while True:
            while time_offset < target_frame_time:
                try:
                    current_av_frame = next(raw_it)
                except StopIteration:
                    exhausted = True
                    break
                time_offset += base_frame_time
            if exhausted:
                break
            if current_av_frame is None:
                try:
                    current_av_frame = next(raw_it)
                except StopIteration:
                    break
            time_offset -= target_frame_time

            total_frame_count += 1
            if total_frame_count <= skip_first_frames:
                continue
            total_frames_evaluated += 1
            if total_frames_evaluated % select_every_nth != 0:
                continue

            rgb = current_av_frame.to_ndarray(format="rgb24")
            frame = rgb.astype(np.float32)
            frame *= np.float32(1.0 / 255.0)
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
        container.close()


def av_ffmpeg_frame_generator(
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
    """PyAV-backed equivalent of `ffmpeg_frame_generator` (including alpha & static images)."""
    ext = os.path.splitext(video)[1].lower()
    if ext in _IMAGE_EXTS:
        with Image.open(video) as raw_img:
            img = ImageOps.exif_transpose(raw_img)
            alpha = "A" in img.getbands()
            w, h = img.size
            new_w, new_h = (
                _target_size(w, h, custom_width, custom_height, downscale_ratio)
                if (custom_width != 0 or custom_height != 0)
                else (w, h)
            )
            yield (w, h, 1.0, 0.0, 1.0, 1.0, 1, new_w, new_h, alpha)
            mode = "RGBA" if alpha else "RGB"
            if img.mode != mode:
                img = img.convert(mode)
            arr = np.array(img, dtype=np.float32) * np.float32(1.0 / 255.0)
            arr = _resize_frame_hwc(arr, new_w, new_h)
            if meta_batch is not None:
                meta_batch.inputs.pop(unique_id, None)
                meta_batch.has_closed_inputs = True
            yield arr
            return

    container = av.open(video)
    try:
        if not container.streams.video:
            raise RuntimeError(f"Failed to find video stream in {video}")
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"

        fps_base = float(stream.average_rate or stream.guessed_rate or 1.0)
        if not math.isfinite(fps_base) or fps_base <= 0:
            fps_base = 1.0
        w = int(stream.codec_context.width or 0)
        h = int(stream.codec_context.height or 0)
        pix_fmt_name = getattr(stream.codec_context.format, "name", "") or ""
        alpha = any(tok in pix_fmt_name for tok in ("yuva", "rgba", "bgra", "gbra", "argb", "abgr"))

        if container.duration is not None and container.duration > 0:
            duration = float(container.duration / av.time_base)
        elif stream.duration is not None and stream.time_base is not None:
            duration = float(stream.duration * stream.time_base)
        else:
            duration = 0.0

        if custom_width != 0 or custom_height != 0:
            new_w, new_h = _target_size(w, h, custom_width, custom_height, downscale_ratio)
        else:
            new_w, new_h = w, h

        eff_dur = max(0.0, duration - start_time) if duration > 0 else 0.0
        target_fps = force_rate or fps_base
        yieldable_frames = target_fps * eff_dur
        if frame_load_cap > 0:
            yieldable_frames = min(yieldable_frames, frame_load_cap) if yieldable_frames > 0 else frame_load_cap

        yield (
            w,
            h,
            fps_base,
            duration,
            fps_base * duration,
            1.0 / target_fps,
            yieldable_frames,
            new_w,
            new_h,
            alpha,
        )

        if start_time > 0:
            try:
                container.seek(int(start_time * av.time_base), any_frame=False, backward=True)
            except Exception:
                pass

        pbar = ProgressBar(yieldable_frames)
        target_dt = 1.0 / target_fps
        next_emit_t = start_time
        frames_added = 0
        prev_frame = None
        fmt = "rgba" if alpha else "rgb24"

        for av_frame in container.decode(stream):
            t = float(av_frame.time) if av_frame.time is not None else (frames_added / fps_base)
            if t + 1e-6 < start_time:
                continue
            if force_rate != 0 and t + 1e-6 < next_emit_t:
                continue
            arr = av_frame.to_ndarray(format=fmt).astype(np.float32) * np.float32(1.0 / 255.0)
            if arr.shape[1] != new_w or arr.shape[0] != new_h:
                arr = _resize_frame_hwc(arr, new_w, new_h)
            if prev_frame is not None:
                inp = yield prev_frame
                pbar.update(1)
                if inp is not None:
                    return
            prev_frame = arr
            frames_added += 1
            if force_rate != 0:
                next_emit_t = start_time + frames_added * target_dt
            if frame_load_cap > 0 and frames_added >= frame_load_cap:
                break

        if meta_batch is not None:
            meta_batch.inputs.pop(unique_id, None)
            meta_batch.has_closed_inputs = True
        if prev_frame is not None:
            yield prev_frame
    finally:
        container.close()


def av_get_audio(file, start_time=0, duration=0):
    """PyAV-backed audio extraction returning {'waveform': (1, C, S) float32, 'sample_rate': sr}."""
    container = av.open(file)
    try:
        if not container.streams.audio:
            raise RuntimeError(f"VHS failed to extract audio from {file}: no audio stream found.")
        stream = container.streams.audio[0]
        sr = int(stream.rate or 44100)
        channels = int(stream.channels or 2)
        layout = stream.layout.name if stream.layout else ("mono" if channels == 1 else "stereo")

        if duration > 0:
            est_bytes = checked_mul(int(math.ceil(duration * sr)), channels, 4, 2)
            check_allocation(est_bytes, torch.device("cpu"), "VHS LoadAudio PCM buffer")

        if start_time > 0:
            try:
                container.seek(int(start_time * av.time_base), any_frame=False, backward=True)
            except Exception:
                pass

        resampler = av.AudioResampler(format="fltp", layout=layout, rate=sr)
        chunks = []
        total_samples = 0
        end_time = (start_time + duration) if duration > 0 else None

        for frame in container.decode(stream):
            ft = float(frame.time) if frame.time is not None else (total_samples / sr)
            if end_time is not None and ft >= end_time:
                break
            resampled_frames = resampler.resample(frame)
            if not resampled_frames:
                continue
            for rf in resampled_frames:
                arr = rf.to_ndarray()  # shape (C, samples) float32 for fltp
                if arr.ndim == 1:
                    arr = arr[np.newaxis, :]
                arr = np.ascontiguousarray(arr, dtype=np.float32)
                n_samp = arr.shape[1]
                # Trim leading samples before start_time
                if start_time > 0 and ft < start_time:
                    skip = int(round((start_time - ft) * sr))
                    if skip >= n_samp:
                        ft += n_samp / sr
                        continue
                    arr = arr[:, skip:]
                    ft += skip / sr
                    n_samp = arr.shape[1]
                # Trim trailing samples past end_time
                if end_time is not None and ft + (n_samp / sr) > end_time:
                    keep = max(0, int(round((end_time - ft) * sr)))
                    arr = arr[:, :keep]
                    n_samp = arr.shape[1]
                if n_samp == 0:
                    continue
                new_total = total_samples + n_samp
                check_allocation(
                    checked_mul(new_total, arr.shape[0], 4, 2),
                    torch.device("cpu"),
                    "VHS LoadAudio PCM buffer",
                )
                chunks.append(arr)
                total_samples = new_total
                ft += n_samp / sr

        if total_samples == 0:
            waveform = torch.zeros((1, channels, 0), dtype=torch.float32)
        else:
            cat = np.concatenate(chunks, axis=1)
            waveform = torch.from_numpy(cat).unsqueeze(0).contiguous()
        return {"waveform": waveform, "sample_rate": sr}
    finally:
        container.close()


def av_audio_to_wav_bytes(audio) -> bytes:
    """Encode ComfyUI AUDIO dict to in-memory WAV bytes using PyAV."""
    wf = audio["waveform"]
    sr = int(audio["sample_rate"])
    check_allocation(checked_mul(tensor_bytes(wf), 2), torch.device("cpu"), "VHS AudioToVHSAudio")
    arr = wf.squeeze(0).detach().to(device="cpu", dtype=torch.float32).contiguous().numpy()
    channels = arr.shape[0]
    layout = "mono" if channels == 1 else "stereo"
    buf = io.BytesIO()
    with av.open(buf, mode="w", format="wav") as container:
        stream = container.add_stream("pcm_s16le", rate=sr)
        stream.layout = layout
        resampler = av.AudioResampler(format="s16", layout=layout, rate=sr)
        frame = av.AudioFrame.from_ndarray(arr, format="fltp", layout=layout)
        frame.sample_rate = sr
        for rf in resampler.resample(frame):
            for pkt in stream.encode(rf):
                container.mux(pkt)
        for pkt in stream.encode(None):
            container.mux(pkt)
    return buf.getvalue()


def av_wav_bytes_to_audio(raw_bytes: bytes) -> dict:
    """Decode in-memory audio bytes to ComfyUI AUDIO dict using PyAV."""
    check_allocation(checked_mul(len(raw_bytes), 4), torch.device("cpu"), "VHS VHSAudioToAudio")
    return av_get_audio(io.BytesIO(raw_bytes))


def _resolve_pyav_codec_and_format(format_ext: str, video_format: dict):
    ext = video_format.get("extension", "mp4").lower()
    main_pass = video_format.get("main_pass", [])

    def _opt(flag, default=None):
        try:
            idx = main_pass.index(flag)
            return main_pass[idx + 1]
        except (ValueError, IndexError):
            return default

    codec_arg = _opt("-c:v") or _opt("-vcodec")
    pix_fmt = _opt("-pix_fmt")
    crf = _opt("-crf") or _opt("-cq")

    codec_map = {
        "h264_nvenc": "libx264",
        "hevc_nvenc": "libx265",
        "av1_nvenc": "libsvtav1",
        "libaom-av1": "libsvtav1",
        "libx264": "libx264",
        "libx265": "libx265",
        "libvpx-vp9": "libvpx-vp9",
        "libsvtav1": "libsvtav1",
        "prores_ks": "prores_ks",
        "ffv1": "ffv1",
        "gif": "gif",
        "png": "png",
    }
    if codec_arg in codec_map:
        codec = codec_map[codec_arg]
    elif "h265" in format_ext or "hevc" in format_ext:
        codec = "libx265"
    elif "av1" in format_ext:
        codec = "libsvtav1"
    elif "webm" in format_ext or ext == "webm":
        codec = "libvpx-vp9"
    elif "prores" in format_ext.lower():
        codec = "prores_ks"
    elif "ffv1" in format_ext:
        codec = "ffv1"
    elif "gif" in format_ext or ext == "gif":
        codec = "gif"
    elif "png" in format_ext or "png" in ext:
        codec = "png"
    else:
        codec = "libx264"

    if not pix_fmt:
        if codec in ("libx264", "libx265", "libsvtav1", "libvpx-vp9"):
            pix_fmt = "yuv420p"
        elif codec == "prores_ks":
            pix_fmt = "yuva444p10le"
        elif codec == "ffv1":
            pix_fmt = "yuv420p"
        else:
            pix_fmt = "rgb24"

    container_fmt_map = {
        "mp4": "mp4",
        "mov": "mov",
        "mkv": "matroska",
        "webm": "webm",
        "gif": "gif",
    }
    container_fmt = container_fmt_map.get(ext)
    return codec, pix_fmt, crf, container_fmt


def av_video_process(
    format_ext,
    video_format,
    video_metadata,
    file_path,
    dimensions,
    frame_rate,
    loop_count,
    is_16bit,
    has_alpha,
):
    """Generator matching `ffmpeg_process` protocol using in-process PyAV."""
    frame_data = yield
    codec, pix_fmt, crf, container_fmt = _resolve_pyav_codec_and_format(format_ext, video_format)
    w, h = int(dimensions[0]), int(dimensions[1])
    channels = 4 if has_alpha else 3
    src_dtype = np.uint16 if is_16bit else np.uint8
    in_fmt = ("rgba64le" if has_alpha else "rgb48le") if is_16bit else ("rgba" if has_alpha else "rgb24")

    # PNG sequence format (e.g. 8bit-png / 16bit-png)
    if codec == "png" and "%" in file_path:
        total_frames_output = 0
        idx = 1
        while frame_data is not None:
            arr = np.frombuffer(frame_data, dtype=src_dtype).reshape((h, w, channels))
            if is_16bit:
                arr = (arr >> 8).astype(np.uint8)
            out_png = file_path % idx
            Image.fromarray(arr, mode="RGBA" if has_alpha else "RGB").save(out_png)
            idx += 1
            total_frames_output += 1
            frame_data = yield
        yield total_frames_output
        return

    # GIF via Pillow if codec == gif (reliable palette quantization in-process)
    if codec == "gif":
        pil_frames = []
        total_frames_output = 0
        while frame_data is not None:
            check_allocation(
                checked_mul(len(pil_frames) + 1, h, w, channels, 2),
                torch.device("cpu"),
                "VHS VideoCombine PyAV gif",
            )
            arr = np.frombuffer(frame_data, dtype=src_dtype).reshape((h, w, channels))
            if is_16bit:
                arr = (arr >> 8).astype(np.uint8)
            pil_frames.append(Image.fromarray(arr, mode="RGBA" if has_alpha else "RGB"))
            total_frames_output += 1
            frame_data = yield
        if pil_frames:
            pil_frames[0].save(
                file_path,
                format="GIF",
                save_all=True,
                append_images=pil_frames[1:],
                duration=max(1, round(1000 / float(frame_rate))),
                loop=loop_count,
                disposal=2,
            )
        yield total_frames_output
        return

    fps_frac = Fraction(str(frame_rate)).limit_denominator(10000)
    container = av.open(file_path, mode="w", format=container_fmt)
    try:
        if video_format.get("save_metadata", "False") != "False":
            for k, v in video_metadata.items():
                try:
                    container.metadata[k] = json.dumps(v)
                except Exception:
                    pass

        stream = container.add_stream(codec, rate=fps_frac)
        stream.width = w
        stream.height = h
        try:
            stream.pix_fmt = pix_fmt
        except Exception:
            stream.pix_fmt = "yuv420p"

        opts = {}
        if crf is not None and codec in ("libx264", "libx265", "libvpx-vp9", "libsvtav1"):
            opts["crf"] = str(crf)
        if codec == "libvpx-vp9" and crf is not None:
            opts["b"] = "0"
        if opts:
            stream.options = opts

        total_frames_output = 0
        cached_for_loop = [] if loop_count > 0 else None

        def _encode_bytes(raw_buf):
            nonlocal total_frames_output
            arr = np.frombuffer(raw_buf, dtype=src_dtype).reshape((h, w, channels))
            if is_16bit and in_fmt in ("rgb48le", "rgba64le"):
                arr = (arr >> 8).astype(np.uint8)
                vf = av.VideoFrame.from_ndarray(arr, format="rgba" if has_alpha else "rgb24")
            else:
                vf = av.VideoFrame.from_ndarray(arr, format=in_fmt)
            vf.pts = total_frames_output
            for pkt in stream.encode(vf):
                container.mux(pkt)
            total_frames_output += 1

        while frame_data is not None:
            if cached_for_loop is not None:
                check_allocation(
                    checked_mul(len(cached_for_loop) + 1, len(frame_data)),
                    torch.device("cpu"),
                    "VHS VideoCombine loop buffer",
                )
                cached_for_loop.append(frame_data)
            _encode_bytes(frame_data)
            frame_data = yield

        if cached_for_loop:
            for _ in range(loop_count):
                for raw_buf in cached_for_loop:
                    _encode_bytes(raw_buf)

        for pkt in stream.encode(None):
            container.mux(pkt)
    finally:
        container.close()

    yield total_frames_output


def av_mux_audio(video_file, audio, video_format, frame_rate, total_frames_output, out_path):
    """Mux encoded video file with ComfyUI AUDIO tensor using PyAV (stream-copying video)."""
    wf = audio["waveform"]
    sr = int(audio["sample_rate"])
    check_allocation(checked_mul(tensor_bytes(wf), 2), torch.device("cpu"), "VHS VideoCombine PyAV audio mux")

    arr = wf.squeeze(0).detach().to(device="cpu", dtype=torch.float32).contiguous().numpy()
    channels = arr.shape[0]
    layout = "mono" if channels == 1 else "stereo"

    # Match video duration (pad or trim)
    video_dur = total_frames_output / float(frame_rate)
    target_samples = max(1, int(round(video_dur * sr)))
    if video_format.get("trim_to_audio", "False") == "False":
        if arr.shape[1] < target_samples:
            pad_bytes = checked_mul(channels, target_samples, 4)
            check_allocation(pad_bytes, torch.device("cpu"), "VHS VideoCombine audio pad")
            padded = np.zeros((channels, target_samples), dtype=np.float32)
            padded[:, : arr.shape[1]] = arr
            arr = padded
        elif arr.shape[1] > target_samples:
            arr = arr[:, :target_samples]

    ext = video_format.get("extension", "mp4").lower()
    if ext == "webm":
        audio_codec = "libopus"
        target_sr = 48000 if sr not in (8000, 12000, 16000, 24000, 48000) else sr
    else:
        audio_codec = "aac"
        target_sr = sr

    with av.open(video_file, mode="r") as in_vid, av.open(out_path, mode="w") as out_cont:
        in_vstream = in_vid.streams.video[0]
        out_vstream = out_cont.add_stream_from_template(in_vstream)
        out_astream = out_cont.add_stream(audio_codec, rate=target_sr)
        out_astream.layout = layout

        for packet in in_vid.demux(in_vstream):
            if packet.dts is None:
                continue
            packet.stream = out_vstream
            out_cont.mux(packet)

        resampler = av.AudioResampler(
            format=out_astream.codec_context.format.name,
            layout=layout,
            rate=target_sr,
        )
        # Encode audio in 1-second chunks to keep RAM flat
        chunk_samples = sr
        for offset in range(0, arr.shape[1], chunk_samples):
            chunk = np.ascontiguousarray(arr[:, offset : offset + chunk_samples], dtype=np.float32)
            af = av.AudioFrame.from_ndarray(chunk, format="fltp", layout=layout)
            af.sample_rate = sr
            for rf in resampler.resample(af):
                for pkt in out_astream.encode(rf):
                    out_cont.mux(pkt)
        for rf in resampler.resample(None):
            for pkt in out_astream.encode(rf):
                out_cont.mux(pkt)
        for pkt in out_astream.encode(None):
            out_cont.mux(pkt)
