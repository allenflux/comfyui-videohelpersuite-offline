# comfyui-videohelpersuite-offline 1.8.0 Packaging & Acceptance Record

## Provenance
- **Maintenance Repository**: https://github.com/allenflux/comfyui-videohelpersuite-offline
- **Upstream Repository**: https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite
- **Upstream Commit**: `4d907bee61e92c2e65af3bd6383a4e4d356126d1` (upstream version `1.7.9`)
- **Package Name / Version**: `comfyui-videohelpersuite-offline` `1.8.0` (`PublisherId = "thirdparty"`)
- **License**: GNU General Public License v3.0 (original `LICENSE` and upstream attribution retained)

## Dependencies
- **Bundled / Vendored Dependencies**: None (`dependencies = []`)
- **Base-Image Dependencies Used**: `torch`, `numpy`, `Pillow`, `av` (PyAV 19.0.2 with built-in `libx264`, `libx265`, `libvpx-vp9`, `libsvtav1`, `prores_ks`, `ffv1`, `gif`, `png`, `aac`, `libopus`, `pcm_s16le`), `comfy.memory_management`, `comfy.system_memory`, `comfy.model_management`.
- **Optional External Tools**: If `cv2` (`opencv-python-headless`), system `ffmpeg`, `gifski`, or `yt-dlp` are present in the container, they are resolved lazily at execution time; when `cv2` or `ffmpeg` CLI are absent (as in minimal offline ComfyUI images), `_pyav_backend.py` seamlessly executes video/audio decode, encode, and muxing in-process via PyAV.

## Stability, Offline & Anti-OOM Changes
1. **Zero startup side effects**:
   - Deferred `cv2`, `av`, `imageio_ffmpeg`, `ffmpeg`, `gifski`, `yt-dlp`, and `comfy.model_management` imports/discovery until runtime execution.
   - Guarded `PromptServer.instance` accesses so headless/offline imports never fail.
   - No `install.py` or runtime `pip`/`uv` invocations.
2. **Video loading OOM & correctness fixes (`videohelpersuite/load_video_nodes.py`)**:
   - Fixed upstream inverted `vae is not None` vs `vae is None` frame-byte calculation (which underestimated RGB float32 frame RAM by 40x).
   - Fixed `memory_limit_mb` `NoneType *= int` crash.
   - Replaced host+swap `psutil` calculation with cgroup-aware `comfy.system_memory.virtual_memory_available()` + `comfy.memory_management.check_cpu_allocation` preflight before frame decoding, plus pre-allocated/bounded-chunk frame materialization.
   - Fixed `ffmpeg_frame_generator` partial-read buffer slice bug (`current_bytes[current_offset:current_offset+n]`), eliminated unnecessary `float64` promotion, and ensured `cv2.VideoCapture.release()` and `ffmpeg` termination in `finally` blocks (including `BaseException` / `RAMPressureInterrupt`).
3. **Preflight RAM/VRAM guards (`_offline_memory.py`)**:
   - Guarded `VHS_LoadVideo*`, `VHS_LoadImages*`, `VHS_LoadAudio*`, `VHS_MergeImages/Masks/Latents` (also fixing upstream `MergeImages` missing height-mismatch check on `shape[1]`), `VHS_DuplicateImages/Masks/Latents`, `VHS_SelectImages/Masks/Latents`, `VHS_VAEDecodeBatched`/`VHS_VAEEncodeBatched` (pre-allocated output tensor instead of 2x `torch.cat`), `VHS_VideoCombine` (`image/gif`, `image/webp`, `pre_pass`, `pingpong`, audio mux), `VHS_AudioToVHSAudio`, `VHS_VHSAudioToAudio`, and `VHS_Unbatch`.
4. **Concurrency, FD & process hygiene**:
   - Unique per-call temp files for FFmpeg metadata and image-sequence concat lists (cleaned up in `finally`).
   - Fixed `BatchManager.close_inputs()` generator lookup (`[0]` instead of `[-1]`).
   - Reaped cancelled streaming preview `ffmpeg` processes (`await proc.wait()`) and bounded `query_cache` (256) and `download_history` (128) as LRU caches.
   - Fixed `get_audio` channel layout parsing for surround layouts (`5.1`, `7.1`, `quad`, etc.) with incremental RAM budgeting.
   - Fixed `WrappedPreviewer.process_previews` `movedim(-1, 1)` axis order and added `@torch.no_grad()`.
   - Sorted `INPUT_TYPES` schema lists (`FolderOfImages.IMG_EXTENSIONS`, `video_formats/*.json`, input directory listing) so `/object_info` and `comfy-nodes.json` are 100% deterministic across `PYTHONHASHSEED` and filesystems.

## Target Verification Environment
- **Container Image**: `comfyui:0.46.0-5090-test` overlaid with ComfyUI branch including `comfy.memory_management.check_cpu_allocation` and `comfy.system_memory`
- **Platform**: `linux/amd64`, glibc `2.39`, Python `3.12.3`, PyTorch `2.14.1+cu130` (`--cpu --offline --network none`)
- **Media Stack in Clean Container**: `cv2=MISSING`, `ffmpeg CLI=None`, `imageio_ffmpeg=MISSING`, `av=19.0.2`, `PIL=13.0.0`, `numpy=2.5.4`
- **Container Cgroup Limit**: `2,621,440,000` bytes (`2500 MiB`)

## Startup, Workflow & Memory Acceptance Measurements
- **Cold-start API Ready Time (`--cpu --offline --network none`)**:
  - Baseline (no custom nodes): `8.415s`, `VmRSS=1,098,504 kB`, `cgroup_current=835,805,184 B`
  - With `comfyui-videohelpersuite-offline` only: `8.181s`, `import_time=0.0s`, `VmRSS=1,099,556 kB` (`+1.0 MiB`), `cgroup_current=848,429,056 B`
- **Node Manifest (`comfy-nodes.json`)**: `version: 1`, **40/40** `VHS_*` nodes exported from clean `/object_info` (empty `input/`), zero missing/extra/duplicate IDs.
- **Unit & Fault-Injection Suite (`tests/test_offline_vhs.py`)**: 6/6 tests PASSED (`5.67s`), covering zero-subprocess lightweight startup, `VHS_MergeImages` height mismatch + CPU budget refusal & recovery, `VHS_DuplicateImages` / `VHS_SelectImages`, `VHS_VAEDecodeBatched` / `VHS_VAEEncodeBatched`, CUDA VRAM budget injection, PyAV MP4/audio/GIF/RGBA roundtrips, `memory_limit_mb` enforcement, and 1-byte-over-budget `RAMPressureInterrupt` injection + recovery.
- **Live ComfyUI `/prompt` Acceptance (2500 MiB isolated container, `--network none`)**:
  - **Normal workflow**: `VHS_LoadVideoPath` -> `VHS_MergeImages` -> `VHS_VideoCombine` (`video/h264-mp4` + audio mux) -> `PASS` (`11,049 B` valid MP4, 8 decoded frames + audio stream verified by PyAV).
  - **Over-budget OOM test**: `VHS_LoadVideoPath` -> `VHS_DuplicateImages(multiply_by=50000)` (~`10.30 GiB` requested vs `1.63 GiB` available) -> rejected in `12 ms` **before allocation** via `RAMPressureInterrupt`; ComfyUI remained healthy.
  - **Recovery workflow**: `VHS_LoadVideoFFmpegPath` -> `VHS_VideoCombine` (`image/gif`, `pingpong=True`) in the same ComfyUI process -> `PASS` (`377 B` GIF).
  - **Observed Container Metrics**: `cgroup_limit=2,621,440,000 B`, `cgroup_peak=884,944,896 B` (`844 MiB`), `VmHWM=1,132,772 kB`, `oom_kill_delta=0`.
- **Scope Note**: CUDA budget refusal was verified by fault injection (`model_management.get_free_memory`); physical GPU hardware execution and private Registry upload/signing remain to be run in the target GPU / Registry signing environment.

## Acceptance Summary
| Category | Status | Scope / Evidence |
| --- | --- | --- |
| 制品 (Artifact) | 通过 | ZIP root contains `__init__.py`, `pyproject.toml`, `comfy-nodes.json`, `LICENSE`, `PACKAGING.md`; no `install.py`; verified unpack & SHA-256 |
| 安装 (Install) | 通过 | Pure offline unpack with zero `pip`/`uv`/install hooks; `dependencies = []`; runs cleanly without `cv2`/`ffmpeg` CLI |
| 启动 (Cold Start) | 通过 | `0.0s` import, `+1.0 MiB` idle RAM delta, zero startup subprocesses, 40/40 `VHS_*` nodes registered |
| 运行 (Workflow) | 通过 | 6/6 unit tests + live ComfyUI `/prompt` MP4+audio & GIF+pingpong workflows verified via PyAV |
| 资源 (RAM / VRAM) | 通过 (CPU实测 / CUDA注入) | 10.30 GiB over-budget refused before allocation (`RAMPressureInterrupt`), `oom_kill_delta=0`, recovery workflow passed; physical CUDA unverified on Mac host |
| 索引 (Registry Index) | 未验收 | Pending upload & signed verification submission to private Registry |


## Registry 1.8.1

发布者为 `allenflux`。旧包 1.8.0 的 SHA-256 为 `e351aca32528fee106fb37efa2231c88bfbc4a59e2460b8c6cf06d22e1b9c646`。程序、依赖和节点清单保持逐文件一致。本版采集与验收记录随同校验值单独保存。

## Security Hardening (1.8.2, 2026-12-26)

- Hardened `try_download_video` (`videohelpersuite/utils.py`): added SSRF URL validation, `--no-playlist`, `--socket-timeout 20`, `--max-filesize 512M`, `--retries 2`, and `timeout=300` on the `yt-dlp` subprocess.
