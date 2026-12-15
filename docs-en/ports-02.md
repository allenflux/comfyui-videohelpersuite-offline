# VideoHelperSuite · Node reference

[Node index](nodes.md) · [Previous](ports-01.md) · [Next](ports-03.md)

| Node | Workflow ID (class_type) | Required / optional | Outputs |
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

Workflow ID `VHS_SelectLatest` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Select Latest 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-011.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `filename_prefix` | `STRING` | Text |
| Required | `filename_postfix` | `STRING` | Text |
| Output 1 | `Filename` | `STRING` | Text |

<a name="node-12"></a>

### Unbatch 🎥🅥🅗🅢

Workflow ID `VHS_Unbatch` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Unbatch 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-012.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `batched` | `COMFY_MATCHTYPE_V3` | — |
| Output 1 | `unbatched` | `COMFY_MATCHTYPE_V3` | — |

<a name="node-13"></a>

### Video Combine 🎥🅥🅗🅢

Workflow ID `VHS_VideoCombine` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Video Combine 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-013.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `images` | `IMAGE` | Image batch |
| Required | `frame_rate` | `FLOAT` | Float |
| Required | `loop_count` | `INT` | 0 to 100 |
| Required | `filename_prefix` | `STRING` | Text |
| Required | `format` | `COMBO` | Dropdown |
| Required | `pingpong` | `BOOLEAN` | Boolean |
| Required | `save_output` | `BOOLEAN` | Boolean |
| Optional | `audio` | `AUDIO` | Audio |
| Optional | `meta_batch` | `VHS_BatchManager` | — |
| Optional | `vae` | `VAE` | VAE |
| Output 1 | `Filenames` | `VHS_FILENAMES` | — |

This node can serve as a workflow output.

<a name="node-14"></a>

### Video Info (Loaded) 🎥🅥🅗🅢

Workflow ID `VHS_VideoInfoLoaded` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Video Info (Loaded) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-014.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video_info` | `VHS_VIDEOINFO` | — |
| Output 1 | `fps🟦` | `FLOAT` | Float |
| Output 2 | `frame_count🟦` | `INT` | Integer |
| Output 3 | `duration🟦` | `FLOAT` | Float |
| Output 4 | `width🟦` | `INT` | Integer |
| Output 5 | `height🟦` | `INT` | Integer |

<a name="node-15"></a>

### Video Info (Source) 🎥🅥🅗🅢

Workflow ID `VHS_VideoInfoSource` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Video Info (Source) 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-015.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video_info` | `VHS_VIDEOINFO` | — |
| Output 1 | `fps🟨` | `FLOAT` | Float |
| Output 2 | `frame_count🟨` | `INT` | Integer |
| Output 3 | `duration🟨` | `FLOAT` | Float |
| Output 4 | `width🟨` | `INT` | Integer |
| Output 5 | `height🟨` | `INT` | Integer |

<a name="node-16"></a>

### Video Info 🎥🅥🅗🅢

Workflow ID `VHS_VideoInfo` · Menu `Video Helper Suite 🎥🅥🅗🅢`

![Video Info 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-016.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `video_info` | `VHS_VIDEOINFO` | — |
| Output 1 | `source_fps🟨` | `FLOAT` | Float |
| Output 2 | `source_frame_count🟨` | `INT` | Integer |
| Output 3 | `source_duration🟨` | `FLOAT` | Float |
| Output 4 | `source_width🟨` | `INT` | Integer |
| Output 5 | `source_height🟨` | `INT` | Integer |
| Output 6 | `loaded_fps🟦` | `FLOAT` | Float |
| Output 7 | `loaded_frame_count🟦` | `INT` | Integer |
| Output 8 | `loaded_duration🟦` | `FLOAT` | Float |
| Output 9 | `loaded_width🟦` | `INT` | Integer |
| Output 10 | `loaded_height🟦` | `INT` | Integer |

<a name="node-17"></a>

### Audio to legacy VHS\_AUDIO🎥🅥🅗🅢

Workflow ID `VHS_AudioToVHSAudio` · Menu `Video Helper Suite 🎥🅥🅗🅢/audio`

![Audio to legacy VHS_AUDIO🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-017.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `audio` | `AUDIO` | Audio |
| Output 1 | `vhs_audio` | `VHS_AUDIO` | — |

<a name="node-18"></a>

### Legacy VHS\_AUDIO to Audio🎥🅥🅗🅢

Workflow ID `VHS_VHSAudioToAudio` · Menu `Video Helper Suite 🎥🅥🅗🅢/audio`

![Legacy VHS_AUDIO to Audio🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-018.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `vhs_audio` | `VHS_AUDIO` | — |
| Output 1 | `audio` | `AUDIO` | Audio |

<a name="node-19"></a>

### Load Audio (Path)🎥🅥🅗🅢

Workflow ID `VHS_LoadAudio` · Menu `Video Helper Suite 🎥🅥🅗🅢/audio`

![Load Audio (Path)🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-019.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `audio_file` | `STRING` | Text |
| Optional | `seek_seconds` | `FLOAT` | Float |
| Optional | `duration` | `FLOAT` | 0 to 10000000 |
| Output 1 | `audio` | `AUDIO` | Audio |
| Output 2 | `duration` | `FLOAT` | Float |

<a name="node-20"></a>

### Load Audio (Upload)🎥🅥🅗🅢

Workflow ID `VHS_LoadAudioUpload` · Menu `Video Helper Suite 🎥🅥🅗🅢/audio`

![Load Audio (Upload)🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-020.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `audio` | `COMBO` | Dropdown |
| Optional | `start_time` | `FLOAT` | 0 to 10000000 |
| Optional | `duration` | `FLOAT` | 0 to 10000000 |
| Output 1 | `audio` | `AUDIO` | Audio |
| Output 2 | `duration` | `FLOAT` | Float |

[Node index](nodes.md) · [Previous](ports-01.md) · [Next](ports-03.md)
