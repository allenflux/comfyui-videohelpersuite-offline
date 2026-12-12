# ComfyUI VideoHelperSuite (Offline & OOM-Guarded)

Maintained offline fork of [Kosinkadink/ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite) (GPL-3.0), hardened for production ComfyUI stability, lightweight offline cold-starts, and preflight RAM/VRAM OOM prevention.

## Compatibility

- Preserves all **40** upstream `NODE_CLASS_MAPPINGS` IDs (`class_type`), `NODE_DISPLAY_NAME_MAPPINGS`, `INPUT_TYPES`, `RETURN_TYPES`, `video_formats/*.json`, `web/js/` frontend extensions, and HTTP preview routes (`/vhs/*`).
- Zero `install.py` hooks, zero runtime `pip`/`uv` installs, zero network calls at startup.
- Uses libraries already provided by the target ComfyUI base image (`torch`, `numpy`, `Pillow`, `opencv-python-headless`, `av`, system `ffmpeg`).

## Key Stability & Anti-OOM Hardening

1. **Lightweight startup & lazy dependencies**:
   - Deferred `cv2`, `av`, `imageio_ffmpeg`, and `ffmpeg`/`gifski`/`yt-dlp` discovery until node/route execution. Zero subprocesses spawned during ComfyUI import.
   - Safe import when `PromptServer.instance` is not initialized.
2. **Fixed upstream video-loading OOM bugs (`load_video_nodes.py`)**:
   - Fixed inverted `vae is not None` vs `vae is None` memory estimation (upstream underestimated RGB float32 frame memory by **40x**).
   - Fixed `memory_limit_mb` `NoneType *= int` crash.
   - Replaced host+swap `psutil` check with cgroup-aware container RAM estimation + `comfy.memory_management.check_cpu_allocation` preflight **before** frame decoding, plus pre-allocated / bounded chunked collection.
   - Fixed `ffmpeg_frame_generator` partial-read buffer slice bug (`current_bytes[current_offset:current_offset+n]`), eliminated unnecessary `float64` promotion, and ensured `cv2.VideoCapture.release()` and `ffmpeg` subprocess termination in `finally` blocks.
3. **Preflight RAM/VRAM guards across memory-amplifying nodes (`_offline_memory.py`)**:
   - Guarded `VHS_LoadVideo*`, `VHS_LoadImages*`, `VHS_LoadAudio*`, `VHS_MergeImages/Masks/Latents` (also fixing upstream `MergeImages` missing height-mismatch check), `VHS_DuplicateImages/Masks/Latents`, `VHS_SelectImages/Masks/Latents`, `VHS_VAEDecodeBatched`, `VHS_VAEEncodeBatched` (pre-allocated slice writes instead of 2x `torch.cat`), `VHS_VideoCombine` (`image/gif`, `image/webp`, `pre_pass`, `pingpong`, audio mux), and `VHS_Unbatch`.
4. **Process, FD & concurrency hardening**:
   - Unique temp files for FFmpeg metadata and image-sequence concat lists (no concurrent overwrite race), cleaned up in `finally`.
   - Fixed `BatchManager.close_inputs()` indexing (`[0]` instead of `[-1]`) so suspended generators are actually closed.
   - Reaped cancelled streaming `ffmpeg` processes (`await proc.wait()`) and bounded `query_cache` / `download_history` as LRU caches.
   - Fixed `get_audio` channel layout parsing for surround layouts (`5.1`, `7.1`, `quad`, etc.) with incremental RAM budgeting.

## License & Attribution

Upstream project: [Kosinkadink/ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite) (upstream commit `4d907bee61e92c2e65af3bd6383a4e4d356126d1`).  
Licensed under **GNU General Public License v3.0** — see [LICENSE](./LICENSE).  
Packaging & acceptance details: see [PACKAGING.md](./PACKAGING.md).
