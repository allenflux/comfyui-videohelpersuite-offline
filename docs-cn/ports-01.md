# ComfyUI-VideoHelperSuite · 接线图册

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

```mermaid
flowchart LR
    N["Load Image (Path)"]
    A["image · STRING<br/>custom_width · INT<br/>custom_height · INT"] -->|必填| N
    B["vae · VAE"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>mask · MASK"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Load Images (Path)"]
    A["directory · STRING"] -->|必填| N
    B["image_load_cap · INT<br/>skip_first_images · INT<br/>select_every_nth · INT<br/>meta_batch · VHS_BatchManager"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>MASK<br/>frame_count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Load Images (Upload)"]
    A["directory · COMBO"] -->|必填| N
    B["image_load_cap · INT<br/>skip_first_images · INT<br/>select_every_nth · INT<br/>meta_batch · VHS_BatchManager"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>MASK<br/>frame_count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Load Video (Path)"]
    A["video · STRING<br/>force_rate · FLOAT<br/>custom_width · INT<br/>custom_height · INT<br/>另有 3 项"] -->|必填| N
    B["meta_batch · VHS_BatchManager<br/>vae · VAE<br/>format · COMBO"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>frame_count · INT<br/>audio · AUDIO<br/>video_info · VHS_VIDEOINFO"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Load Video (Upload)"]
    A["video · COMBO<br/>force_rate · FLOAT<br/>custom_width · INT<br/>custom_height · INT<br/>另有 3 项"] -->|必填| N
    B["meta_batch · VHS_BatchManager<br/>vae · VAE<br/>format · COMBO"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>frame_count · INT<br/>audio · AUDIO<br/>video_info · VHS_VIDEOINFO"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Load Video FFmpeg (Path)"]
    A["video · STRING<br/>force_rate · FLOAT<br/>custom_width · INT<br/>custom_height · INT<br/>另有 2 项"] -->|必填| N
    B["meta_batch · VHS_BatchManager<br/>vae · VAE<br/>format · COMBO"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>mask · MASK<br/>audio · AUDIO<br/>video_info · VHS_VIDEOINFO"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Load Video FFmpeg (Upload)"]
    A["video · COMBO<br/>force_rate · FLOAT<br/>custom_width · INT<br/>custom_height · INT<br/>另有 2 项"] -->|必填| N
    B["meta_batch · VHS_BatchManager<br/>vae · VAE<br/>format · COMBO"] -->|可选| N
    N -->|输出| Z["IMAGE<br/>mask · MASK<br/>audio · AUDIO<br/>video_info · VHS_VIDEOINFO"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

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

```mermaid
flowchart LR
    N["Meta Batch Manager"]
    A["frames_per_batch · INT"] -->|必填| N
    N -->|输出| Z["meta_batch · VHS_BatchManager"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `frames_per_batch` | `INT` | 整数 |
| 输出 1 | `meta_batch` | `VHS_BatchManager` | — |

<a name="node-9"></a>

### Prune Outputs 🎥🅥🅗🅢

工作流标识 `VHS_PruneOutputs`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

```mermaid
flowchart LR
    N["Prune Outputs"]
    A["filenames · VHS_FILENAMES<br/>options · COMBO"] -->|必填| N
    N --> Z["执行终点"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `filenames` | `VHS_FILENAMES` | — |
| 必填 | `options` | `COMBO` | 下拉选项 |

可作为工作流执行终点。

<a name="node-10"></a>

### Select Filename 🎥🅥🅗🅢

工作流标识 `VHS_SelectFilename`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

```mermaid
flowchart LR
    N["Select Filename"]
    A["filenames · VHS_FILENAMES<br/>index · INT"] -->|必填| N
    N -->|输出| Z["Filename · STRING"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `filenames` | `VHS_FILENAMES` | — |
| 必填 | `index` | `INT` | 整数 |
| 输出 1 | `Filename` | `STRING` | 文本 |

[返回节点索引](../README.md#catalog)　·　[下一页](ports-02.md)
