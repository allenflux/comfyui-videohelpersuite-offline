<h1 align="center"><img width="100%" src="docs-cn/art/header.svg" alt="VideoHelperSuite · 分批处理视频帧，再合入原始音轨"></h1>

<p align="center"><a href="#catalog"><img src="docs-cn/art/catalog.svg" alt="节点索引" width="144"></a>　<a href="#install"><img src="docs-cn/art/setup.svg" alt="安装指南" width="144"></a>　<a href="https://github.com/allenflux/comfyui-workflow-checks/blob/main/workflows/104-frame-count.json"><img src="docs-cn/art/example.svg" alt="示例工作流" width="144"></a></p>

在视频文件、图像批次和音频之间转换。可以按帧率读取素材、分批处理长视频，再把处理后的画面与音轨合成为成片。

## 使用示例

![按帧率读取视频 → 分批处理画面 → 接回原始音轨 → 合成为新视频](docs-cn/art/workflow.svg)

<a name="install"></a>

## 安装与定位

接口参考版本 **1.8.1**　·　**40** 个节点　·　部署基线 **Linux x86_64 / Python 3.12 / ComfyUI 0.48.1**

配置好对应的 Registry 后，执行以下命令。`--no-deps` 会跳过依赖安装，运行时使用镜像和包内提供的依赖。

```bash
comfy node install comfyui-videohelpersuite-offline@1.8.1 --mode local --no-deps --exit-on-fail
```

重启 ComfyUI 后，在画布上双击并搜索 **Load Image (Path) 🎥🅥🅗🅢**。导入 API 工作流时，用下表中的 `class_type` 核对节点标识。

<a name="catalog"></a>

## 节点索引

点击节点名查看接线图。实线表示必填输入或输出，虚线表示可选输入。`COMBO` 表示下拉选择。端口较多时，图中每组展示前四项，完整顺序见图下方的表格。

| 节点接线图 | 工作流 class_type | 必填 / 可选 | 输出类型 |
|:---|:---|---:|:---|
| [Load Image (Path) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-1) | `VHS_LoadImagePath` | 3 / 1 | `IMAGE` · `MASK` |
| [Load Images (Path) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-2) | `VHS_LoadImagesPath` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Images (Upload) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-3) | `VHS_LoadImages` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Video (Path) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-4) | `VHS_LoadVideoPath` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video (Upload) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-5) | `VHS_LoadVideo` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video FFmpeg (Path) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-6) | `VHS_LoadVideoFFmpegPath` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Load Video FFmpeg (Upload) 🎥🅥🅗🅢](docs-cn/ports-01.md#node-7) | `VHS_LoadVideoFFmpeg` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Meta Batch Manager 🎥🅥🅗🅢](docs-cn/ports-01.md#node-8) | `VHS_BatchManager` | 1 / 0 | `VHS_BatchManager` |
| [Prune Outputs 🎥🅥🅗🅢](docs-cn/ports-01.md#node-9) | `VHS_PruneOutputs` | 2 / 0 | 执行终点 |
| [Select Filename 🎥🅥🅗🅢](docs-cn/ports-01.md#node-10) | `VHS_SelectFilename` | 2 / 0 | `STRING` |
| [Select Latest 🎥🅥🅗🅢](docs-cn/ports-02.md#node-11) | `VHS_SelectLatest` | 2 / 0 | `STRING` |
| [Unbatch 🎥🅥🅗🅢](docs-cn/ports-02.md#node-12) | `VHS_Unbatch` | 1 / 0 | `COMFY_MATCHTYPE_V3` |
| [Video Combine 🎥🅥🅗🅢](docs-cn/ports-02.md#node-13) | `VHS_VideoCombine` | 7 / 3 | `VHS_FILENAMES` |
| [Video Info (Loaded) 🎥🅥🅗🅢](docs-cn/ports-02.md#node-14) | `VHS_VideoInfoLoaded` | 1 / 0 | `FLOAT` · `INT` |
| [Video Info (Source) 🎥🅥🅗🅢](docs-cn/ports-02.md#node-15) | `VHS_VideoInfoSource` | 1 / 0 | `FLOAT` · `INT` |
| [Video Info 🎥🅥🅗🅢](docs-cn/ports-02.md#node-16) | `VHS_VideoInfo` | 1 / 0 | `FLOAT` · `INT` |
| [Audio to legacy VHS\_AUDIO🎥🅥🅗🅢](docs-cn/ports-02.md#node-17) | `VHS_AudioToVHSAudio` | 1 / 0 | `VHS_AUDIO` |
| [Legacy VHS\_AUDIO to Audio🎥🅥🅗🅢](docs-cn/ports-02.md#node-18) | `VHS_VHSAudioToAudio` | 1 / 0 | `AUDIO` |
| [Load Audio (Path)🎥🅥🅗🅢](docs-cn/ports-02.md#node-19) | `VHS_LoadAudio` | 1 / 2 | `AUDIO` · `FLOAT` |
| [Load Audio (Upload)🎥🅥🅗🅢](docs-cn/ports-02.md#node-20) | `VHS_LoadAudioUpload` | 1 / 2 | `AUDIO` · `FLOAT` |
| [VAE Decode Batched 🎥🅥🅗🅢](docs-cn/ports-03.md#node-21) | `VHS_VAEDecodeBatched` | 3 / 0 | `IMAGE` |
| [VAE Encode Batched 🎥🅥🅗🅢](docs-cn/ports-03.md#node-22) | `VHS_VAEEncodeBatched` | 3 / 0 | `LATENT` |
| [Get Image Count 🎥🅥🅗🅢](docs-cn/ports-03.md#node-23) | `VHS_GetImageCount` | 1 / 0 | `INT` |
| [Merge Images 🎥🅥🅗🅢](docs-cn/ports-03.md#node-24) | `VHS_MergeImages` | 5 / 0 | `IMAGE` · `INT` |
| [Repeat Images 🎥🅥🅗🅢](docs-cn/ports-03.md#node-25) | `VHS_DuplicateImages` | 2 / 0 | `IMAGE` · `INT` |
| [Select Every Nth Image 🎥🅥🅗🅢](docs-cn/ports-03.md#node-26) | `VHS_SelectEveryNthImage` | 3 / 0 | `IMAGE` · `INT` |
| [Select Images 🎥🅥🅗🅢](docs-cn/ports-03.md#node-27) | `VHS_SelectImages` | 4 / 0 | `IMAGE` |
| [Split Images 🎥🅥🅗🅢](docs-cn/ports-03.md#node-28) | `VHS_SplitImages` | 2 / 0 | `IMAGE` · `INT` |
| [Get Latent Count 🎥🅥🅗🅢](docs-cn/ports-03.md#node-29) | `VHS_GetLatentCount` | 1 / 0 | `INT` |
| [Merge Latents 🎥🅥🅗🅢](docs-cn/ports-03.md#node-30) | `VHS_MergeLatents` | 5 / 0 | `LATENT` · `INT` |
| [Repeat Latents 🎥🅥🅗🅢](docs-cn/ports-04.md#node-31) | `VHS_DuplicateLatents` | 2 / 0 | `LATENT` · `INT` |
| [Select Every Nth Latent 🎥🅥🅗🅢](docs-cn/ports-04.md#node-32) | `VHS_SelectEveryNthLatent` | 3 / 0 | `LATENT` · `INT` |
| [Select Latents 🎥🅥🅗🅢](docs-cn/ports-04.md#node-33) | `VHS_SelectLatents` | 4 / 0 | `LATENT` |
| [Split Latents 🎥🅥🅗🅢](docs-cn/ports-04.md#node-34) | `VHS_SplitLatents` | 2 / 0 | `LATENT` · `INT` |
| [Get Mask Count 🎥🅥🅗🅢](docs-cn/ports-04.md#node-35) | `VHS_GetMaskCount` | 1 / 0 | `INT` |
| [Merge Masks 🎥🅥🅗🅢](docs-cn/ports-04.md#node-36) | `VHS_MergeMasks` | 5 / 0 | `MASK` · `INT` |
| [Repeat Masks 🎥🅥🅗🅢](docs-cn/ports-04.md#node-37) | `VHS_DuplicateMasks` | 2 / 0 | `MASK` · `INT` |
| [Select Every Nth Mask 🎥🅥🅗🅢](docs-cn/ports-04.md#node-38) | `VHS_SelectEveryNthMask` | 3 / 0 | `MASK` · `INT` |
| [Select Masks 🎥🅥🅗🅢](docs-cn/ports-04.md#node-39) | `VHS_SelectMasks` | 4 / 0 | `MASK` |
| [Split Masks 🎥🅥🅗🅢](docs-cn/ports-04.md#node-40) | `VHS_SplitMasks` | 2 / 0 | `MASK` · `INT` |

## 参考资料

[打包说明](PACKAGING.md)　 / 　[许可协议](LICENSE)　 / 　[原版说明](#original)

<a name="original"></a>

## 原版说明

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
