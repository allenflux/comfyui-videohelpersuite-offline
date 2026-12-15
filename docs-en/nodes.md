# VideoHelperSuite · Node index

[Back to README](../README.en.md) · [简体中文](../docs-cn/nodes.md)

Nodes are grouped by ComfyUI menu. Select a node for its wiring diagram, parameters and outputs. Use the exact `class_type` in API workflows.

Solid lines indicate required inputs and outputs. Dashed lines indicate optional inputs. Diagrams show up to four ports per group. The tables list every port in order.

<details>
<summary>Jump to a menu</summary>

- [Video Helper Suite 🎥🅥🅗🅢](#group-1) (16)
- [Video Helper Suite 🎥🅥🅗🅢/audio](#group-2) (4)
- [Video Helper Suite 🎥🅥🅗🅢/batched nodes](#group-3) (2)
- [Video Helper Suite 🎥🅥🅗🅢/image](#group-4) (6)
- [Video Helper Suite 🎥🅥🅗🅢/latent](#group-5) (6)
- [Video Helper Suite 🎥🅥🅗🅢/mask](#group-6) (6)

</details>

<a name="group-1"></a>

### Video Helper Suite 🎥🅥🅗🅢

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Load Image (Path) 🎥🅥🅗🅢](ports-01.md#node-1) | `VHS_LoadImagePath` | 3 / 1 | `IMAGE` · `MASK` |
| [Load Images (Path) 🎥🅥🅗🅢](ports-01.md#node-2) | `VHS_LoadImagesPath` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Images (Upload) 🎥🅥🅗🅢](ports-01.md#node-3) | `VHS_LoadImages` | 1 / 4 | `IMAGE` · `MASK` · `INT` |
| [Load Video (Path) 🎥🅥🅗🅢](ports-01.md#node-4) | `VHS_LoadVideoPath` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video (Upload) 🎥🅥🅗🅢](ports-01.md#node-5) | `VHS_LoadVideo` | 7 / 3 | `IMAGE` · `INT` · `AUDIO` … |
| [Load Video FFmpeg (Path) 🎥🅥🅗🅢](ports-01.md#node-6) | `VHS_LoadVideoFFmpegPath` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Load Video FFmpeg (Upload) 🎥🅥🅗🅢](ports-01.md#node-7) | `VHS_LoadVideoFFmpeg` | 6 / 3 | `IMAGE` · `MASK` · `AUDIO` … |
| [Meta Batch Manager 🎥🅥🅗🅢](ports-01.md#node-8) | `VHS_BatchManager` | 1 / 0 | `VHS_BatchManager` |
| [Prune Outputs 🎥🅥🅗🅢](ports-01.md#node-9) | `VHS_PruneOutputs` | 2 / 0 | Output node |
| [Select Filename 🎥🅥🅗🅢](ports-01.md#node-10) | `VHS_SelectFilename` | 2 / 0 | `STRING` |
| [Select Latest 🎥🅥🅗🅢](ports-02.md#node-11) | `VHS_SelectLatest` | 2 / 0 | `STRING` |
| [Unbatch 🎥🅥🅗🅢](ports-02.md#node-12) | `VHS_Unbatch` | 1 / 0 | `COMFY_MATCHTYPE_V3` |
| [Video Combine 🎥🅥🅗🅢](ports-02.md#node-13) | `VHS_VideoCombine` | 7 / 3 | `VHS_FILENAMES` |
| [Video Info (Loaded) 🎥🅥🅗🅢](ports-02.md#node-14) | `VHS_VideoInfoLoaded` | 1 / 0 | `FLOAT` · `INT` |
| [Video Info (Source) 🎥🅥🅗🅢](ports-02.md#node-15) | `VHS_VideoInfoSource` | 1 / 0 | `FLOAT` · `INT` |
| [Video Info 🎥🅥🅗🅢](ports-02.md#node-16) | `VHS_VideoInfo` | 1 / 0 | `FLOAT` · `INT` |

<a name="group-2"></a>

### Video Helper Suite 🎥🅥🅗🅢/audio

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Audio to legacy VHS\_AUDIO🎥🅥🅗🅢](ports-02.md#node-17) | `VHS_AudioToVHSAudio` | 1 / 0 | `VHS_AUDIO` |
| [Legacy VHS\_AUDIO to Audio🎥🅥🅗🅢](ports-02.md#node-18) | `VHS_VHSAudioToAudio` | 1 / 0 | `AUDIO` |
| [Load Audio (Path)🎥🅥🅗🅢](ports-02.md#node-19) | `VHS_LoadAudio` | 1 / 2 | `AUDIO` · `FLOAT` |
| [Load Audio (Upload)🎥🅥🅗🅢](ports-02.md#node-20) | `VHS_LoadAudioUpload` | 1 / 2 | `AUDIO` · `FLOAT` |

<a name="group-3"></a>

### Video Helper Suite 🎥🅥🅗🅢/batched nodes

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [VAE Decode Batched 🎥🅥🅗🅢](ports-03.md#node-21) | `VHS_VAEDecodeBatched` | 3 / 0 | `IMAGE` |
| [VAE Encode Batched 🎥🅥🅗🅢](ports-03.md#node-22) | `VHS_VAEEncodeBatched` | 3 / 0 | `LATENT` |

<a name="group-4"></a>

### Video Helper Suite 🎥🅥🅗🅢/image

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Get Image Count 🎥🅥🅗🅢](ports-03.md#node-23) | `VHS_GetImageCount` | 1 / 0 | `INT` |
| [Merge Images 🎥🅥🅗🅢](ports-03.md#node-24) | `VHS_MergeImages` | 5 / 0 | `IMAGE` · `INT` |
| [Repeat Images 🎥🅥🅗🅢](ports-03.md#node-25) | `VHS_DuplicateImages` | 2 / 0 | `IMAGE` · `INT` |
| [Select Every Nth Image 🎥🅥🅗🅢](ports-03.md#node-26) | `VHS_SelectEveryNthImage` | 3 / 0 | `IMAGE` · `INT` |
| [Select Images 🎥🅥🅗🅢](ports-03.md#node-27) | `VHS_SelectImages` | 4 / 0 | `IMAGE` |
| [Split Images 🎥🅥🅗🅢](ports-03.md#node-28) | `VHS_SplitImages` | 2 / 0 | `IMAGE` · `INT` |

<a name="group-5"></a>

### Video Helper Suite 🎥🅥🅗🅢/latent

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Get Latent Count 🎥🅥🅗🅢](ports-03.md#node-29) | `VHS_GetLatentCount` | 1 / 0 | `INT` |
| [Merge Latents 🎥🅥🅗🅢](ports-03.md#node-30) | `VHS_MergeLatents` | 5 / 0 | `LATENT` · `INT` |
| [Repeat Latents 🎥🅥🅗🅢](ports-04.md#node-31) | `VHS_DuplicateLatents` | 2 / 0 | `LATENT` · `INT` |
| [Select Every Nth Latent 🎥🅥🅗🅢](ports-04.md#node-32) | `VHS_SelectEveryNthLatent` | 3 / 0 | `LATENT` · `INT` |
| [Select Latents 🎥🅥🅗🅢](ports-04.md#node-33) | `VHS_SelectLatents` | 4 / 0 | `LATENT` |
| [Split Latents 🎥🅥🅗🅢](ports-04.md#node-34) | `VHS_SplitLatents` | 2 / 0 | `LATENT` · `INT` |

<a name="group-6"></a>

### Video Helper Suite 🎥🅥🅗🅢/mask

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Get Mask Count 🎥🅥🅗🅢](ports-04.md#node-35) | `VHS_GetMaskCount` | 1 / 0 | `INT` |
| [Merge Masks 🎥🅥🅗🅢](ports-04.md#node-36) | `VHS_MergeMasks` | 5 / 0 | `MASK` · `INT` |
| [Repeat Masks 🎥🅥🅗🅢](ports-04.md#node-37) | `VHS_DuplicateMasks` | 2 / 0 | `MASK` · `INT` |
| [Select Every Nth Mask 🎥🅥🅗🅢](ports-04.md#node-38) | `VHS_SelectEveryNthMask` | 3 / 0 | `MASK` · `INT` |
| [Select Masks 🎥🅥🅗🅢](ports-04.md#node-39) | `VHS_SelectMasks` | 4 / 0 | `MASK` |
| [Split Masks 🎥🅥🅗🅢](ports-04.md#node-40) | `VHS_SplitMasks` | 2 / 0 | `MASK` · `INT` |
