# VideoHelperSuite · 接线图册

[返回节点索引](../README.md#catalog)　·　[下一页](ports-02.md)

| 节点接线图 | 工作流 class_type | 必填 / 可选 | 输出类型 |
|:---|:---|---:|:---|
| [Load Image (Path) 🎥🅥🅗🅢](#node-1) | `VHS_LoadImagePath` | 3 / 1 | `IMAGE` · `MASK` |
| [Load Images (Path) 🎥🅥🅗🅢](#node-2) | `VHS_LoadImagesPath` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Images (Upload) 🎥🅥🅗🅢](#node-3) | `VHS_LoadImages` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Video (Path) 🎥🅥🅗🅢](#node-4) | `VHS_LoadVideoPath` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video (Upload) 🎥🅥🅗🅢](#node-5) | `VHS_LoadVideo` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video FFmpeg (Path) 🎥🅥🅗🅢](#node-6) | `VHS_LoadVideoFFmpegPath` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Load Video FFmpeg (Upload) 🎥🅥🅗🅢](#node-7) | `VHS_LoadVideoFFmpeg` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Meta Batch Manager 🎥🅥🅗🅢](#node-8) | `VHS_BatchManager` | 1 / 0 | `VHS_BatchManager` |
| [Prune Outputs 🎥🅥🅗🅢](#node-9) | `VHS_PruneOutputs` | 2 / 0 | 执行终点 |
| [Select Filename 🎥🅥🅗🅢](#node-10) | `VHS_SelectFilename` | 2 / 0 | `STRING` |

<a name="node-1"></a>

### Load Image (Path) 🎥🅥🅗🅢

工作流标识 `VHS_LoadImagePath`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Image (Path) 🎥🅥🅗🅢 · 接线图](art/node-001.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `image` | `STRING` | 文本 |
| 必填 | `custom_width` | `INT` | 0 ～ 8192 |
| 必填 | `custom_height` | `INT` | 0 ～ 8192 |
| 可选 | `vae` | `VAE` | 图像编解码器 |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `mask` | `MASK` | 遮罩 |

<a name="node-2"></a>

### Load Images (Path) 🎥🅥🅗🅢

工作流标识 `VHS_LoadImagesPath`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Images (Path) 🎥🅥🅗🅢 · 接线图](art/node-002.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `directory` | `STRING` | 文本 |
| 可选 | `image_load_cap` | `INT` | 整数 |
| 可选 | `skip_first_images` | `INT` | 整数 |
| 可选 | `select_every_nth` | `INT` | 整数 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `MASK` | `MASK` | 遮罩 |
| 输出 3 | `frame_count` | `INT` | 整数 |

<a name="node-3"></a>

### Load Images (Upload) 🎥🅥🅗🅢

工作流标识 `VHS_LoadImages`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Images (Upload) 🎥🅥🅗🅢 · 接线图](art/node-003.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `directory` | `COMBO` | 下拉选项 |
| 可选 | `image_load_cap` | `INT` | 整数 |
| 可选 | `skip_first_images` | `INT` | 整数 |
| 可选 | `select_every_nth` | `INT` | 整数 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `MASK` | `MASK` | 遮罩 |
| 输出 3 | `frame_count` | `INT` | 整数 |

<a name="node-4"></a>

### Load Video (Path) 🎥🅥🅗🅢

工作流标识 `VHS_LoadVideoPath`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Video (Path) 🎥🅥🅗🅢 · 接线图](art/node-004.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video` | `STRING` | 文本 |
| 必填 | `force_rate` | `FLOAT` | 0 ～ 60 |
| 必填 | `custom_width` | `INT` | 0 ～ 8192 |
| 必填 | `custom_height` | `INT` | 0 ～ 8192 |
| 必填 | `frame_load_cap` | `INT` | 整数 |
| 必填 | `skip_first_frames` | `INT` | 整数 |
| 必填 | `select_every_nth` | `INT` | 整数 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 可选 | `vae` | `VAE` | 图像编解码器 |
| 可选 | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `frame_count` | `INT` | 整数 |
| 输出 3 | `audio` | `AUDIO` | 音频 |
| 输出 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-5"></a>

### Load Video (Upload) 🎥🅥🅗🅢

工作流标识 `VHS_LoadVideo`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Video (Upload) 🎥🅥🅗🅢 · 接线图](art/node-005.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video` | `COMBO` | 下拉选项 |
| 必填 | `force_rate` | `FLOAT` | 0 ～ 60 |
| 必填 | `custom_width` | `INT` | 0 ～ 8192 |
| 必填 | `custom_height` | `INT` | 0 ～ 8192 |
| 必填 | `frame_load_cap` | `INT` | 整数 |
| 必填 | `skip_first_frames` | `INT` | 整数 |
| 必填 | `select_every_nth` | `INT` | 整数 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 可选 | `vae` | `VAE` | 图像编解码器 |
| 可选 | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `frame_count` | `INT` | 整数 |
| 输出 3 | `audio` | `AUDIO` | 音频 |
| 输出 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-6"></a>

### Load Video FFmpeg (Path) 🎥🅥🅗🅢

工作流标识 `VHS_LoadVideoFFmpegPath`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Video FFmpeg (Path) 🎥🅥🅗🅢 · 接线图](art/node-006.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video` | `STRING` | 文本 |
| 必填 | `force_rate` | `FLOAT` | 0 ～ 60 |
| 必填 | `custom_width` | `INT` | 0 ～ 8192 |
| 必填 | `custom_height` | `INT` | 0 ～ 8192 |
| 必填 | `frame_load_cap` | `INT` | 整数 |
| 必填 | `start_time` | `FLOAT` | 浮点数 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 可选 | `vae` | `VAE` | 图像编解码器 |
| 可选 | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `mask` | `MASK` | 遮罩 |
| 输出 3 | `audio` | `AUDIO` | 音频 |
| 输出 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-7"></a>

### Load Video FFmpeg (Upload) 🎥🅥🅗🅢

工作流标识 `VHS_LoadVideoFFmpeg`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Load Video FFmpeg (Upload) 🎥🅥🅗🅢 · 接线图](art/node-007.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video` | `COMBO` | 下拉选项 |
| 必填 | `force_rate` | `FLOAT` | 0 ～ 60 |
| 必填 | `custom_width` | `INT` | 0 ～ 8192 |
| 必填 | `custom_height` | `INT` | 0 ～ 8192 |
| 必填 | `frame_load_cap` | `INT` | 整数 |
| 必填 | `start_time` | `FLOAT` | 浮点数 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 可选 | `vae` | `VAE` | 图像编解码器 |
| 可选 | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `mask` | `MASK` | 遮罩 |
| 输出 3 | `audio` | `AUDIO` | 音频 |
| 输出 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-8"></a>

### Meta Batch Manager 🎥🅥🅗🅢

工作流标识 `VHS_BatchManager`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Meta Batch Manager 🎥🅥🅗🅢 · 接线图](art/node-008.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `frames_per_batch` | `INT` | 整数 |
| 输出 1 | `meta_batch` | `VHS_BatchManager` | — |

<a name="node-9"></a>

### Prune Outputs 🎥🅥🅗🅢

工作流标识 `VHS_PruneOutputs`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Prune Outputs 🎥🅥🅗🅢 · 接线图](art/node-009.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `filenames` | `VHS_FILENAMES` | — |
| 必填 | `options` | `COMBO` | 下拉选项 |

可作为工作流执行终点。

<a name="node-10"></a>

### Select Filename 🎥🅥🅗🅢

工作流标识 `VHS_SelectFilename`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Select Filename 🎥🅥🅗🅢 · 接线图](art/node-010.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `filenames` | `VHS_FILENAMES` | — |
| 必填 | `index` | `INT` | 整数 |
| 输出 1 | `Filename` | `STRING` | 文本 |

[返回节点索引](../README.md#catalog)　·　[下一页](ports-02.md)
