# VideoHelperSuite · 接线图册

[返回节点索引](../README.md#catalog)　·　[上一页](ports-01.md)　·　[下一页](ports-03.md)

| 节点接线图 | 工作流 class_type | 必填 / 可选 | 输出类型 |
|:---|:---|---:|:---|
| [Select Latest 🎥🅥🅗🅢](#node-11) | `VHS_SelectLatest` | 2 / 0 | `STRING` |
| [Unbatch 🎥🅥🅗🅢](#node-12) | `VHS_Unbatch` | 1 / 0 | `COMFY_MATCHTYPE_V3` |
| [Video Combine 🎥🅥🅗🅢](#node-13) | `VHS_VideoCombine` | 7 / 3 | `VHS_FILENAMES` |
| [Video Info (Loaded) 🎥🅥🅗🅢](#node-14) | `VHS_VideoInfoLoaded` | 1 / 0 | `FLOAT` · `INT` |
| [Video Info (Source) 🎥🅥🅗🅢](#node-15) | `VHS_VideoInfoSource` | 1 / 0 | `FLOAT` · `INT` |
| [Video Info 🎥🅥🅗🅢](#node-16) | `VHS_VideoInfo` | 1 / 0 | `FLOAT` · `INT` |
| [Audio to legacy VHS\_AUDIO🎥🅥🅗🅢](#node-17) | `VHS_AudioToVHSAudio` | 1 / 0 | `VHS_AUDIO` |
| [Legacy VHS\_AUDIO to Audio🎥🅥🅗🅢](#node-18) | `VHS_VHSAudioToAudio` | 1 / 0 | `AUDIO` |
| [Load Audio (Path)🎥🅥🅗🅢](#node-19) | `VHS_LoadAudio` | 1 / 2 | `AUDIO` · `FLOAT` |
| [Load Audio (Upload)🎥🅥🅗🅢](#node-20) | `VHS_LoadAudioUpload` | 1 / 2 | `AUDIO` · `FLOAT` |

<a name="node-11"></a>

### Select Latest 🎥🅥🅗🅢

工作流标识 `VHS_SelectLatest`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Select Latest 🎥🅥🅗🅢 · 接线图](art/node-011.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `filename_prefix` | `STRING` | 文本 |
| 必填 | `filename_postfix` | `STRING` | 文本 |
| 输出 1 | `Filename` | `STRING` | 文本 |

<a name="node-12"></a>

### Unbatch 🎥🅥🅗🅢

工作流标识 `VHS_Unbatch`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Unbatch 🎥🅥🅗🅢 · 接线图](art/node-012.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `batched` | `COMFY_MATCHTYPE_V3` | — |
| 输出 1 | `unbatched` | `COMFY_MATCHTYPE_V3` | — |

<a name="node-13"></a>

### Video Combine 🎥🅥🅗🅢

工作流标识 `VHS_VideoCombine`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Video Combine 🎥🅥🅗🅢 · 接线图](art/node-013.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `images` | `IMAGE` | 图像批次 |
| 必填 | `frame_rate` | `FLOAT` | 浮点数 |
| 必填 | `loop_count` | `INT` | 0 ～ 100 |
| 必填 | `filename_prefix` | `STRING` | 文本 |
| 必填 | `format` | `COMBO` | 下拉选项 |
| 必填 | `pingpong` | `BOOLEAN` | 布尔值 |
| 必填 | `save_output` | `BOOLEAN` | 布尔值 |
| 可选 | `audio` | `AUDIO` | 音频 |
| 可选 | `meta_batch` | `VHS_BatchManager` | — |
| 可选 | `vae` | `VAE` | 图像编解码器 |
| 输出 1 | `Filenames` | `VHS_FILENAMES` | — |

可作为工作流执行终点。

<a name="node-14"></a>

### Video Info (Loaded) 🎥🅥🅗🅢

工作流标识 `VHS_VideoInfoLoaded`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Video Info (Loaded) 🎥🅥🅗🅢 · 接线图](art/node-014.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video_info` | `VHS_VIDEOINFO` | — |
| 输出 1 | `fps🟦` | `FLOAT` | 浮点数 |
| 输出 2 | `frame_count🟦` | `INT` | 整数 |
| 输出 3 | `duration🟦` | `FLOAT` | 浮点数 |
| 输出 4 | `width🟦` | `INT` | 整数 |
| 输出 5 | `height🟦` | `INT` | 整数 |

<a name="node-15"></a>

### Video Info (Source) 🎥🅥🅗🅢

工作流标识 `VHS_VideoInfoSource`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Video Info (Source) 🎥🅥🅗🅢 · 接线图](art/node-015.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video_info` | `VHS_VIDEOINFO` | — |
| 输出 1 | `fps🟨` | `FLOAT` | 浮点数 |
| 输出 2 | `frame_count🟨` | `INT` | 整数 |
| 输出 3 | `duration🟨` | `FLOAT` | 浮点数 |
| 输出 4 | `width🟨` | `INT` | 整数 |
| 输出 5 | `height🟨` | `INT` | 整数 |

<a name="node-16"></a>

### Video Info 🎥🅥🅗🅢

工作流标识 `VHS_VideoInfo`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢`

![Video Info 🎥🅥🅗🅢 · 接线图](art/node-016.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `video_info` | `VHS_VIDEOINFO` | — |
| 输出 1 | `source_fps🟨` | `FLOAT` | 浮点数 |
| 输出 2 | `source_frame_count🟨` | `INT` | 整数 |
| 输出 3 | `source_duration🟨` | `FLOAT` | 浮点数 |
| 输出 4 | `source_width🟨` | `INT` | 整数 |
| 输出 5 | `source_height🟨` | `INT` | 整数 |
| 输出 6 | `loaded_fps🟦` | `FLOAT` | 浮点数 |
| 输出 7 | `loaded_frame_count🟦` | `INT` | 整数 |
| 输出 8 | `loaded_duration🟦` | `FLOAT` | 浮点数 |
| 输出 9 | `loaded_width🟦` | `INT` | 整数 |
| 输出 10 | `loaded_height🟦` | `INT` | 整数 |

<a name="node-17"></a>

### Audio to legacy VHS\_AUDIO🎥🅥🅗🅢

工作流标识 `VHS_AudioToVHSAudio`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/audio`

![Audio to legacy VHS_AUDIO🎥🅥🅗🅢 · 接线图](art/node-017.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `audio` | `AUDIO` | 音频 |
| 输出 1 | `vhs_audio` | `VHS_AUDIO` | — |

<a name="node-18"></a>

### Legacy VHS\_AUDIO to Audio🎥🅥🅗🅢

工作流标识 `VHS_VHSAudioToAudio`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/audio`

![Legacy VHS_AUDIO to Audio🎥🅥🅗🅢 · 接线图](art/node-018.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `vhs_audio` | `VHS_AUDIO` | — |
| 输出 1 | `audio` | `AUDIO` | 音频 |

<a name="node-19"></a>

### Load Audio (Path)🎥🅥🅗🅢

工作流标识 `VHS_LoadAudio`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/audio`

![Load Audio (Path)🎥🅥🅗🅢 · 接线图](art/node-019.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `audio_file` | `STRING` | 文本 |
| 可选 | `seek_seconds` | `FLOAT` | 浮点数 |
| 可选 | `duration` | `FLOAT` | 0 ～ 10000000 |
| 输出 1 | `audio` | `AUDIO` | 音频 |
| 输出 2 | `duration` | `FLOAT` | 浮点数 |

<a name="node-20"></a>

### Load Audio (Upload)🎥🅥🅗🅢

工作流标识 `VHS_LoadAudioUpload`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/audio`

![Load Audio (Upload)🎥🅥🅗🅢 · 接线图](art/node-020.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `audio` | `COMBO` | 下拉选项 |
| 可选 | `start_time` | `FLOAT` | 0 ～ 10000000 |
| 可选 | `duration` | `FLOAT` | 0 ～ 10000000 |
| 输出 1 | `audio` | `AUDIO` | 音频 |
| 输出 2 | `duration` | `FLOAT` | 浮点数 |

[返回节点索引](../README.md#catalog)　·　[上一页](ports-01.md)　·　[下一页](ports-03.md)
