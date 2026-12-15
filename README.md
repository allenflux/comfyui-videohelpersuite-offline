# VideoHelperSuite

简体中文 · [English](README.en.md)

## 简介

在视频文件、图像批次和音频之间转换。

**主要功能**

- 通过 `frames_per_batch` 分批读取长视频
- 可调整帧率和抽帧间隔，保留原始音轨
- 导出时可设置循环次数或往返播放

<details>
<summary>常用参数的可选值</summary>

- [Load Video (Upload) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-5) · `format`  
  `None` · `AnimateDiff` · `Mochi` · `LTXV` · `Hunyuan` · `Cosmos` · `Wan` · `H3`

</details>

<a name="catalog"></a>

[查看全部 40 个节点及接线图](docs-cn/nodes.md)

## 示例

<details>
<summary>剪辑视频并保留原声</summary>

按指定帧率把视频读成图像批次，长片可分批处理。合成时接回原始音轨，核对输出帧率和总帧数，检查声音与画面是否同步。

相关节点　[Load Video (Upload) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-5) · [Meta Batch Manager 🎥🅥🅗🅢](docs-cn/ports-01.md#node-8) · [Video Combine 🎥🅥🅗🅢](docs-cn/ports-02.md#node-13)

![剪辑视频并保留原声](docs-cn/art/workflow.svg)

![Load Video (Upload) 🎥🅥🅗🅢 接线图](docs-cn/art/node-005.svg)

</details>

<details>
<summary>统计重复后的帧数</summary>

把两帧图像按 `multiply_by` 设定的 `3` 倍重复，再统计批次帧数。

示例节点　[Repeat Images 🎥🅥🅗🅢](docs-cn/ports-03.md#node-25)

![统计重复后的帧数](docs-cn/art/node-025.svg)

</details>

## ComfyUI 工作流

[统计重复后的帧数 · API JSON](https://github.com/allenflux/comfyui-workflow-checks/blob/main/workflows/104-frame-count.json)

预览文本应包含 `6`。

<a name="install"></a>

## 安装

先安装 [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 和 `comfy-cli`，将 CLI 指向提供此版本的 Registry。

```bash
comfy node install comfyui-videohelpersuite-offline@1.8.1 --mode local --no-deps --exit-on-fail
```

`--no-deps` 会跳过依赖安装，运行时使用镜像和包中已有的依赖。重启 ComfyUI 后，双击画布搜索 `Load Video (Upload) 🎥🅥🅗🅢`。

参考环境为 Linux x86_64、Python 3.12 和 ComfyUI 0.48.1。

---

[打包说明](PACKAGING.md) · [许可协议](LICENSE)

<a name="original"></a>

<details>
<summary>展开查看原有文档、来源与版本说明</summary>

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


</details>
