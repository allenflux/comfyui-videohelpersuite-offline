import collections
import functools
import hashlib
import os
import re
import shutil
import subprocess
import time
from collections.abc import Iterable, Mapping
from typing import Union

import torch
from torch import Tensor

import folder_paths
import server
from .._offline_memory import check_allocation
from .logger import logger

BIGMIN = -(2**53 - 1)
BIGMAX = 2**53 - 1
DIMMAX = 8192
ENCODE_ARGS = ("utf-8", "backslashreplace")

_UNSET = object()
_ffmpeg_path_cache = _UNSET
_gifski_path_cache = _UNSET
_ytdl_path_cache = _UNSET


def ffmpeg_suitability(path):
    try:
        version = subprocess.run(
            [path, "-version"],
            check=True,
            capture_output=True,
            timeout=10,
        ).stdout.decode(*ENCODE_ARGS)
    except Exception:
        return 0
    score = 0
    simple_criterion = [
        ("libvpx", 20),
        ("264", 10),
        ("265", 3),
        ("svtav1", 5),
        ("libopus", 1),
    ]
    for criterion in simple_criterion:
        if version.find(criterion[0]) >= 0:
            score += criterion[1]
    copyright_index = version.find("2000-2")
    if copyright_index >= 0:
        copyright_year = version[copyright_index + 6 : copyright_index + 9]
        if copyright_year.isnumeric():
            score += int(copyright_year)
    return score


def get_ffmpeg_path():
    """Lazily resolve ffmpeg executable without spawning subprocesses at import time."""
    global _ffmpeg_path_cache
    if _ffmpeg_path_cache is not _UNSET:
        return _ffmpeg_path_cache

    if "VHS_FORCE_FFMPEG_PATH" in os.environ:
        _ffmpeg_path_cache = os.environ.get("VHS_FORCE_FFMPEG_PATH")
        return _ffmpeg_path_cache

    if "VHS_USE_IMAGEIO_FFMPEG" in os.environ:
        from imageio_ffmpeg import get_ffmpeg_exe
        _ffmpeg_path_cache = get_ffmpeg_exe()
        return _ffmpeg_path_cache

    ffmpeg_paths = []
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg is not None:
        ffmpeg_paths.append(system_ffmpeg)
    if os.path.isfile("ffmpeg"):
        ffmpeg_paths.append(os.path.abspath("ffmpeg"))
    if os.path.isfile("ffmpeg.exe"):
        ffmpeg_paths.append(os.path.abspath("ffmpeg.exe"))

    if not ffmpeg_paths:
        try:
            from imageio_ffmpeg import get_ffmpeg_exe
            ffmpeg_paths.append(get_ffmpeg_exe())
        except Exception:
            logger.info("No system ffmpeg binary or imageio_ffmpeg found; falling back to in-process PyAV backend.")

    if len(ffmpeg_paths) == 0:
        _ffmpeg_path_cache = None
    elif len(ffmpeg_paths) == 1:
        _ffmpeg_path_cache = ffmpeg_paths[0]
    else:
        _ffmpeg_path_cache = max(ffmpeg_paths, key=ffmpeg_suitability)
    return _ffmpeg_path_cache


def get_gifski_path():
    global _gifski_path_cache
    if _gifski_path_cache is not _UNSET:
        return _gifski_path_cache
    path = os.environ.get("VHS_GIFSKI") or os.environ.get("JOV_GIFSKI") or shutil.which("gifski")
    _gifski_path_cache = path
    return _gifski_path_cache


def get_ytdl_path():
    global _ytdl_path_cache
    if _ytdl_path_cache is not _UNSET:
        return _ytdl_path_cache
    path = os.environ.get("VHS_YTDL") or shutil.which("yt-dlp") or shutil.which("youtube-dl")
    _ytdl_path_cache = path
    return _ytdl_path_cache


def __getattr__(name):
    if name == "ffmpeg_path":
        return get_ffmpeg_path()
    if name == "gifski_path":
        return get_gifski_path()
    if name == "ytdl_path":
        return get_ytdl_path()
    if name == "prompt_queue":
        return get_prompt_queue()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class MultiInput(str):
    def __new__(cls, string, allowed_types="*"):
        res = super().__new__(cls, string)
        res.allowed_types = allowed_types
        return res

    def __ne__(self, other):
        if self.allowed_types == "*" or other == "*":
            return False
        return other not in self.allowed_types


imageOrLatent = MultiInput("IMAGE", ["IMAGE", "LATENT"])
floatOrInt = MultiInput("FLOAT", ["FLOAT", "INT"])


class ContainsAll(dict):
    def __contains__(self, other):
        return True

    def __getitem__(self, key):
        return super().get(key, (None, {}))


_MAX_DOWNLOAD_HISTORY = 128
download_history = collections.OrderedDict()


def _usable_media_file(path, directory):
    if not path or not os.path.isfile(path):
        return False
    try:
        # Some providers send a login or processing page as a generic binary
        # download. Check existing cache hits and extractor output as well.
        with open(path, "rb") as stream:
            prefix = stream.read(512).removeprefix(b"\xef\xbb\xbf").lstrip().lower()
        if prefix and not prefix.startswith((b"<!doctype html", b"<html", b"<head>", b"<body")):
            return True
        # Only remove unusable files inside the temporary media cache.
        if os.path.realpath(os.path.dirname(path)) == os.path.realpath(directory):
            os.unlink(path)
    except FileNotFoundError:
        pass
    return False


def try_download_video(url):
    from ._safe_net import bounded_download_to_file, validate_remote_url

    policy = ("VHS_ALLOWED_URL_HOSTS",)
    url = validate_remote_url(url, allow_env_vars=policy, block_private=True)
    directory = folder_paths.get_temp_directory()
    cached = download_history.get(url)
    if cached is not None:
        if _usable_media_file(cached, directory):
            download_history.move_to_end(url)
            return cached
        download_history.pop(url, None)
    os.makedirs(directory, exist_ok=True)
    _max_mb = int(os.environ.get("VHS_MAX_DOWNLOAD_MB", "512"))
    _dl_timeout = int(os.environ.get("VHS_DOWNLOAD_TIMEOUT", "300"))
    if _max_mb <= 0 or _dl_timeout <= 0:
        raise ValueError("Download limits must be positive")
    ytdl = get_ytdl_path()
    if ytdl is None:
        # Keep direct HTTP media usable without exposing its URL to the decoder.
        from urllib.parse import urlsplit

        suffix = os.path.splitext(urlsplit(url).path)[1]
        if not re.fullmatch(r"\.[a-zA-Z0-9]{1,10}", suffix):
            suffix = ".media"
        name = "vhs-" + hashlib.sha256(url.encode()).hexdigest() + suffix
        file = os.path.join(directory, name)
        bounded_download_to_file(
            url, file, max_bytes=_max_mb * 1024 * 1024, total_timeout=_dl_timeout,
            validate_ssrf=True, allow_env_vars=policy, allow_redirects=True,
        )
    else:
        file = _download_with_extractor(ytdl, url, _max_mb, _dl_timeout)
    if not _usable_media_file(file, directory):
        raise RuntimeError("The downloader returned an empty file or a web page instead of media")
    download_history[url] = file
    while len(download_history) > _MAX_DOWNLOAD_HISTORY:
        download_history.popitem(last=False)
    return file


def _download_with_extractor(ytdl, url, max_mb, dl_timeout):
    try:
        res = subprocess.run(
            [
                ytdl, "--ignore-config", "--no-playlist",
                "--socket-timeout", "20", "--retries", "2", "--fragment-retries", "2",
                "--max-filesize", f"{max_mb}M",
                "--print", "after_move:filepath", "-P", folder_paths.get_temp_directory(),
                "--", url,
            ],
            capture_output=True,
            check=True,
            timeout=dl_timeout,
        )
        file = res.stdout.decode(*ENCODE_ARGS).rstrip("\r\n")
    except subprocess.TimeoutExpired as e:
        raise TimeoutError(f"yt-dl timed out after {dl_timeout}s.") from e
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "An error occurred in the yt-dl process:\n" + e.stderr.decode(*ENCODE_ARGS)
        ) from e
    return file


def is_safe_path(path, strict=False):
    if "VHS_STRICT_PATHS" not in os.environ and not strict:
        return True
    basedir = os.path.abspath(".")
    try:
        common_path = os.path.commonpath([basedir, os.path.abspath(path)])
    except Exception:
        return False
    return common_path == basedir


def get_sorted_dir_files_from_directory(
    directory: str,
    skip_first_images: int = 0,
    select_every_nth: int = 1,
    extensions: Iterable = None,
):
    directory = strip_path(directory)
    dir_files = sorted(os.listdir(directory))
    dir_files = [os.path.join(directory, x) for x in dir_files]
    dir_files = [fp for fp in dir_files if os.path.isfile(fp)]
    if extensions is not None:
        ext_set = {e.lower() for e in extensions}
        dir_files = [fp for fp in dir_files if os.path.splitext(fp)[1].lower() in ext_set]
    select_every_nth = max(1, int(select_every_nth))
    dir_files = dir_files[skip_first_images:]
    dir_files = dir_files[0::select_every_nth]
    return dir_files


def calculate_file_hash(filename: str, hash_every_n: int = 1):
    h = hashlib.sha256()
    h.update(filename.encode())
    h.update(str(os.path.getmtime(filename)).encode())
    return h.hexdigest()


def get_prompt_queue():
    inst = getattr(server.PromptServer, "instance", None)
    if inst is None:
        return None
    return getattr(inst, "prompt_queue", None)


def requeue_workflow_unchecked():
    """Requeues the current workflow without checking for multiple requeues."""
    prompt_queue = get_prompt_queue()
    if prompt_queue is None:
        raise RuntimeError("ComfyUI PromptServer is not initialized; cannot requeue workflow.")
    currently_running = prompt_queue.currently_running
    value = next(iter(currently_running.values()))

    if len(value) == 6:
        (_, prompt_id, prompt, extra_data, outputs_to_execute, sensitive) = value
    else:
        (_, prompt_id, prompt, extra_data, outputs_to_execute) = value
        sensitive = {}

    prompt = prompt.copy()
    for uid in prompt:
        if prompt[uid]["class_type"] == "VHS_BatchManager":
            prompt[uid]["inputs"]["requeue"] = prompt[uid]["inputs"].get("requeue", 0) + 1

    number = -server.PromptServer.instance.number
    server.PromptServer.instance.number += 1
    prompt_id = str(server.uuid.uuid4())
    prompt_queue.put((number, prompt_id, prompt, extra_data, outputs_to_execute, sensitive))


requeue_guard = [None, 0, 0, {}]


def requeue_workflow(requeue_required=(-1, True)):
    prompt_queue = get_prompt_queue()
    if prompt_queue is None:
        return
    assert len(prompt_queue.currently_running) == 1
    global requeue_guard

    value = next(iter(prompt_queue.currently_running.values()))
    if len(value) == 6:
        (run_number, _, prompt, extra_data, outputs_to_execute, _) = value
    else:
        (run_number, _, prompt, extra_data, outputs_to_execute) = value

    if requeue_guard[0] != run_number:
        managed_outputs = 0
        for bm_uid in prompt:
            if prompt[bm_uid]["class_type"] == "VHS_BatchManager":
                for output_uid in prompt:
                    if prompt[output_uid]["class_type"] in ["VHS_VideoCombine"]:
                        for inp in prompt[output_uid]["inputs"].values():
                            if inp == [bm_uid, 0]:
                                managed_outputs += 1
        requeue_guard = [run_number, 0, managed_outputs, {}]
    requeue_guard[1] = requeue_guard[1] + 1
    requeue_guard[3][requeue_required[0]] = requeue_required[1]
    if requeue_guard[1] == requeue_guard[2] and max(requeue_guard[3].values()):
        requeue_workflow_unchecked()


_CHANNEL_LAYOUT_MAP = {
    "mono": 1,
    "stereo": 2,
    "2.1": 3,
    "3.0": 3,
    "4.0": 4,
    "quad": 4,
    "5.0": 5,
    "5.1": 6,
    "6.1": 7,
    "7.1": 8,
}


def _parse_audio_channels(layout_str: str) -> int:
    key = layout_str.split("(")[0].strip().lower()
    if key in _CHANNEL_LAYOUT_MAP:
        return _CHANNEL_LAYOUT_MAP[key]
    m = re.match(r"(\d+)\s*channels?", key)
    if m:
        return max(1, int(m.group(1)))
    return 2


def get_audio(file, start_time=0, duration=0):
    ffmpeg = get_ffmpeg_path()
    if ffmpeg is None:
        from ._pyav_backend import av_get_audio
        return av_get_audio(file, start_time=start_time, duration=duration)
    args = [ffmpeg, "-i", file]
    if start_time > 0:
        args += ["-ss", str(start_time)]
    if duration > 0:
        args += ["-t", str(duration)]

    # Preflight approximate PCM size when duration is explicitly requested (48kHz * 2ch * f32)
    if duration > 0:
        est_bytes = int(duration * 48000 * 2 * 4 * 2)
        check_allocation(est_bytes, torch.device("cpu"), "VHS LoadAudio PCM buffer")

    chunk_size = 1024 * 1024  # 1 MiB
    buf = bytearray()
    stderr_chunks = []
    proc = subprocess.Popen(
        args + ["-f", "f32le", "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
    )
    try:
        while True:
            chunk = proc.stdout.read(chunk_size)
            if not chunk:
                break
            # Account for growing bytearray + final transposed contiguous tensor copy
            check_allocation(
                (len(buf) + len(chunk)) * 2,
                torch.device("cpu"),
                "VHS LoadAudio PCM buffer",
            )
            buf.extend(chunk)
        stderr_data = proc.stderr.read() if proc.stderr is not None else b""
        retcode = proc.wait()
    except BaseException:
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            pass
        raise
    finally:
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass

    if retcode != 0:
        raise RuntimeError(
            f"VHS failed to extract audio from {file}:\n" + stderr_data.decode(*ENCODE_ARGS)
        )

    match = re.search(r", (\d+) Hz, ([^,]+), ", stderr_data.decode(*ENCODE_ARGS))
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
    return {"waveform": audio, "sample_rate": ar}


class LazyAudioMap(Mapping):
    def __init__(self, file, start_time, duration):
        self.file = file
        self.start_time = start_time
        self.duration = duration
        self._dict = None

    def __getitem__(self, key):
        if self._dict is None:
            self._dict = get_audio(self.file, self.start_time, self.duration)
        return self._dict[key]

    def __iter__(self):
        if self._dict is None:
            self._dict = get_audio(self.file, self.start_time, self.duration)
        return iter(self._dict)

    def __len__(self):
        if self._dict is None:
            self._dict = get_audio(self.file, self.start_time, self.duration)
        return len(self._dict)


def lazy_get_audio(file, start_time=0, duration=0, **kwargs):
    return LazyAudioMap(file, start_time, duration)


def is_url(url):
    return isinstance(url, str) and url.split("://")[0] in ["http", "https"]


def validate_sequence(path):
    (path, file) = os.path.split(path)
    if not os.path.isdir(path):
        return False
    match = re.search(r"%0?\d+d", file)
    if not match:
        return False
    seq = match.group()
    if seq == "%d":
        seq = r"\d+"
    else:
        seq = r"\d{%s}" % seq[1:-1]
    file_matcher = re.compile(re.sub(r"%0?\d+d", seq, file))
    for entry in os.listdir(path):
        if file_matcher.fullmatch(entry):
            return True
    return False


def strip_path(path):
    if path is None:
        return None
    path = path.strip()
    if path.startswith('"'):
        path = path[1:]
    if path.endswith('"'):
        path = path[:-1]
    return path


def hash_path(path):
    if path is None:
        return "input"
    if is_url(path):
        return "url"
    clean = strip_path(path)
    if not os.path.isfile(clean):
        return "DNE"
    return calculate_file_hash(clean)


def validate_path(path, allow_none=False, allow_url=True):
    if path is None:
        return allow_none
    if is_url(path):
        if not allow_url:
            return "URLs are unsupported for this path"
        return is_safe_path(path)
    if not os.path.isfile(strip_path(path)):
        return "Invalid file path: {}".format(path)
    return is_safe_path(path)


def validate_index(
    index: int,
    length: int = 0,
    is_range: bool = False,
    allow_negative=False,
    allow_missing=False,
) -> int:
    if is_range:
        return index
    if length > 0 and index > length - 1 and not allow_missing:
        raise IndexError(f"Index '{index}' out of range for {length} item(s).")
    if index < 0:
        if not allow_negative:
            raise IndexError(f"Negative indeces not allowed, but was '{index}'.")
        conv_index = length + index
        if conv_index < 0 and not allow_missing:
            raise IndexError(
                f"Index '{index}', converted to '{conv_index}' out of range for {length} item(s)."
            )
        index = conv_index
    return index


def convert_to_index_int(
    raw_index: str,
    length: int = 0,
    is_range: bool = False,
    allow_negative=False,
    allow_missing=False,
) -> int:
    try:
        return validate_index(
            int(raw_index),
            length=length,
            is_range=is_range,
            allow_negative=allow_negative,
            allow_missing=allow_missing,
        )
    except ValueError as e:
        raise ValueError(f"Index '{raw_index}' must be an integer.", e) from e


def convert_str_to_indexes(indexes_str: str, length: int = 0, allow_missing=False) -> list[int]:
    if not indexes_str:
        return []
    int_indexes = list(range(0, length))
    allow_negative = length > 0
    chosen_indexes = []
    groups = [g.strip() for g in indexes_str.split(",")]
    for g in groups:
        if ":" in g:
            index_range = [r.strip() for r in g.split(":", 2)]
            start_index = index_range[0]
            if len(start_index) > 0:
                start_index = convert_to_index_int(
                    start_index,
                    length=length,
                    is_range=True,
                    allow_negative=allow_negative,
                    allow_missing=allow_missing,
                )
            else:
                start_index = 0
            end_index = index_range[1]
            if len(end_index) > 0:
                end_index = convert_to_index_int(
                    end_index,
                    length=length,
                    is_range=True,
                    allow_negative=allow_negative,
                    allow_missing=allow_missing,
                )
            else:
                end_index = length
            step = 1
            if len(index_range) > 2:
                step = index_range[2]
                if len(step) > 0:
                    step = convert_to_index_int(
                        step,
                        length=length,
                        is_range=True,
                        allow_negative=True,
                        allow_missing=True,
                    )
                else:
                    step = 1
            if len(int_indexes) > 0:
                chosen_indexes.extend(int_indexes[start_index:end_index][::step])
            else:
                chosen_indexes.extend(list(range(start_index, end_index, step)))
        else:
            chosen_indexes.append(
                convert_to_index_int(
                    g,
                    length=length,
                    allow_negative=allow_negative,
                    allow_missing=allow_missing,
                )
            )
    return chosen_indexes


def select_indexes(input_obj: Union[Tensor, list], idxs: list):
    if isinstance(input_obj, Tensor):
        if len(idxs) > 0 and input_obj.size(0) > 0:
            per_item = (input_obj.numel() // input_obj.size(0)) * input_obj.element_size()
            check_allocation(len(idxs) * per_item, input_obj.device, "VHS Select indexes")
        return input_obj[idxs]
    return [input_obj[i] for i in idxs]


def merge_filter_args(args, ftype="-vf"):
    try:
        start_index = args.index(ftype) + 1
        index = start_index
        while True:
            index = args.index(ftype, index)
            args[start_index] += "," + args[index + 1]
            args.pop(index)
            args.pop(index)
    except ValueError:
        pass


def select_indexes_from_str(
    input_obj: Union[Tensor, list],
    indexes: str,
    err_if_missing=True,
    err_if_empty=True,
):
    real_idxs = convert_str_to_indexes(indexes, len(input_obj), allow_missing=not err_if_missing)
    if err_if_empty and len(real_idxs) == 0:
        raise ValueError(f"Nothing was selected based on indexes found in '{indexes}'.")
    return select_indexes(input_obj, real_idxs)


def hook(obj, attr):
    def dec(f):
        f = functools.update_wrapper(f, getattr(obj, attr))
        setattr(obj, attr, f)
        return f

    return dec


def cached(duration):
    def dec(f):
        cached_ret = None
        cache_time = 0

        def cached_func():
            nonlocal cache_time, cached_ret
            if time.time() > cache_time + duration or cached_ret is None:
                cache_time = time.time()
                cached_ret = f()
            return cached_ret

        return cached_func

    return dec
