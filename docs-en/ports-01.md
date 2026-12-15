# VideoHelperSuite · Node reference

[Node index](nodes.md) · [Next](ports-02.md)

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Load Image (Path) 🎥🅥🅗🅢](#node-1) | `VHS_LoadImagePath` | 3 / 1 | `IMAGE` · `MASK` |
| [Load Images (Path) 🎥🅥🅗🅢](#node-2) | `VHS_LoadImagesPath` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Images (Upload) 🎥🅥🅗🅢](#node-3) | `VHS_LoadImages` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Video (Path) 🎥🅥🅗🅢](#node-4) | `VHS_LoadVideoPath` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video (Upload) 🎥🅥🅗🅢](#node-5) | `VHS_LoadVideo` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video FFmpeg (Path) 🎥🅥🅗🅢](#node-6) | `VHS_LoadVideoFFmpegPath` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Load Video FFmpeg (Upload) 🎥🅥🅗🅢](#node-7) | `VHS_LoadVideoFFmpeg` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Meta Batch Manager 🎥🅥🅗🅢](#node-8) | `VHS_BatchManager` | 1 / 0 | `VHS_BatchManager` |
| [Prune Outputs 🎥🅥🅗🅢](#node-9) | `VHS_PruneOutputs` | 2 / 0 | Output node |
| [Select Filename 🎥🅥🅗🅢](#node-10) | `VHS_SelectFilename` | 2 / 0 | `STRING` |

<a name="node-1"></a>

### Load Image (Path) 🎥🅥🅗🅢

Workflow ID `VHS_LoadImagePath` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Image (Path) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-001.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `image` | `STRING` | Text |
| Required | `custom_width` | `INT` | 0 to 8192 |
| Required | `custom_height` | `INT` | 0 to 8192 |
| Optional | `vae` | `VAE` | VAE |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `mask` | `MASK` | Mask |

<a name="node-2"></a>

### Load Images (Path) 🎥🅥🅗🅢

Workflow ID `VHS_LoadImagesPath` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Images (Path) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-002.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `directory` | `STRING` | Text |
| Optional | `image_load_cap` | `INT` | Integer |
| Optional | `skip_first_images` | `INT` | Integer |
| Optional | `select_every_nth` | `INT` | Integer |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `MASK` | `MASK` | Mask |
| Output 3 | `frame_count` | `INT` | Integer |

<a name="node-3"></a>

### Load Images (Upload) 🎥🅥🅗🅢

Workflow ID `VHS_LoadImages` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Images (Upload) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-003.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `directory` | `COMBO` | Dropdown |
| Optional | `image_load_cap` | `INT` | Integer |
| Optional | `skip_first_images` | `INT` | Integer |
| Optional | `select_every_nth` | `INT` | Integer |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `MASK` | `MASK` | Mask |
| Output 3 | `frame_count` | `INT` | Integer |

<a name="node-4"></a>

### Load Video (Path) 🎥🅥🅗🅢

Workflow ID `VHS_LoadVideoPath` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Video (Path) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-004.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video` | `STRING` | Text |
| Required | `force_rate` | `FLOAT` | 0 to 60 |
| Required | `custom_width` | `INT` | 0 to 8192 |
| Required | `custom_height` | `INT` | 0 to 8192 |
| Required | `frame_load_cap` | `INT` | Integer |
| Required | `skip_first_frames` | `INT` | Integer |
| Required | `select_every_nth` | `INT` | Integer |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Optional | `vae` | `VAE` | VAE |
| Optional | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `frame_count` | `INT` | Integer |
| Output 3 | `audio` | `AUDIO` | Audio |
| Output 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-5"></a>

### Load Video (Upload) 🎥🅥🅗🅢

Workflow ID `VHS_LoadVideo` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Video (Upload) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-005.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video` | `COMBO` | Dropdown |
| Required | `force_rate` | `FLOAT` | 0 to 60 |
| Required | `custom_width` | `INT` | 0 to 8192 |
| Required | `custom_height` | `INT` | 0 to 8192 |
| Required | `frame_load_cap` | `INT` | Integer |
| Required | `skip_first_frames` | `INT` | Integer |
| Required | `select_every_nth` | `INT` | Integer |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Optional | `vae` | `VAE` | VAE |
| Optional | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `frame_count` | `INT` | Integer |
| Output 3 | `audio` | `AUDIO` | Audio |
| Output 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-6"></a>

### Load Video FFmpeg (Path) 🎥🅥🅗🅢

Workflow ID `VHS_LoadVideoFFmpegPath` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Video FFmpeg (Path) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-006.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video` | `STRING` | Text |
| Required | `force_rate` | `FLOAT` | 0 to 60 |
| Required | `custom_width` | `INT` | 0 to 8192 |
| Required | `custom_height` | `INT` | 0 to 8192 |
| Required | `frame_load_cap` | `INT` | Integer |
| Required | `start_time` | `FLOAT` | Float |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Optional | `vae` | `VAE` | VAE |
| Optional | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `mask` | `MASK` | Mask |
| Output 3 | `audio` | `AUDIO` | Audio |
| Output 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-7"></a>

### Load Video FFmpeg (Upload) 🎥🅥🅗🅢

Workflow ID `VHS_LoadVideoFFmpeg` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Load Video FFmpeg (Upload) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-007.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video` | `COMBO` | Dropdown |
| Required | `force_rate` | `FLOAT` | 0 to 60 |
| Required | `custom_width` | `INT` | 0 to 8192 |
| Required | `custom_height` | `INT` | 0 to 8192 |
| Required | `frame_load_cap` | `INT` | Integer |
| Required | `start_time` | `FLOAT` | Float |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Optional | `vae` | `VAE` | VAE |
| Optional | `format` | `COMBO` | `None` / `AnimateDiff` / `Mochi` / `LTXV` / `Hunyuan` / `Cosmos` / `Wan` / `H3` |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `mask` | `MASK` | Mask |
| Output 3 | `audio` | `AUDIO` | Audio |
| Output 4 | `video_info` | `VHS_VIDEOINFO` | — |

<a name="node-8"></a>

### Meta Batch Manager 🎥🅥🅗🅢

Workflow ID `VHS_BatchManager` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Meta Batch Manager 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-008.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `frames_per_batch` | `INT` | Integer |
| Output 1 | `meta_batch` | `VHS_BatchManager` | — |

<a name="node-9"></a>

### Prune Outputs 🎥🅥🅗🅢

Workflow ID `VHS_PruneOutputs` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Prune Outputs 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-009.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `filenames` | `VHS_FILENAMES` | — |
| Required | `options` | `COMBO` | Dropdown |

This node can serve as a workflow output.

<a name="node-10"></a>

### Select Filename 🎥🅥🅗🅢

Workflow ID `VHS_SelectFilename` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Select Filename 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-010.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `filenames` | `VHS_FILENAMES` | — |
| Required | `index` | `INT` | Integer |
| Output 1 | `Filename` | `STRING` | Text |

[Node index](nodes.md) · [Next](ports-02.md)
