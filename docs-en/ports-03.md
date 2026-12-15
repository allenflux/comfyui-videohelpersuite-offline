# VideoHelperSuite · Node reference

[Node index](nodes.md) · [Previous](ports-02.md) · [Next](ports-04.md)

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [VAE Decode Batched 🎥🅥🅗🅢](#node-21) | `VHS_VAEDecodeBatched` | 3 / 0 | `IMAGE` |
| [VAE Encode Batched 🎥🅥🅗🅢](#node-22) | `VHS_VAEEncodeBatched` | 3 / 0 | `LATENT` |
| [Get Image Count 🎥🅥🅗🅢](#node-23) | `VHS_GetImageCount` | 1 / 0 | `INT` |
| [Merge Images 🎥🅥🅗🅢](#node-24) | `VHS_MergeImages` | 5 / 0 | `IMAGE` · `INT` |
| [Repeat Images 🎥🅥🅗🅢](#node-25) | `VHS_DuplicateImages` | 2 / 0 | `IMAGE` · `INT` |
| [Select Every Nth Image 🎥🅥🅗🅢](#node-26) | `VHS_SelectEveryNthImage` | 3 / 0 | `IMAGE` · `INT` |
| [Select Images 🎥🅥🅗🅢](#node-27) | `VHS_SelectImages` | 4 / 0 | `IMAGE` |
| [Split Images 🎥🅥🅗🅢](#node-28) | `VHS_SplitImages` | 2 / 0 | `IMAGE` · `INT` |
| [Get Latent Count 🎥🅥🅗🅢](#node-29) | `VHS_GetLatentCount` | 1 / 0 | `INT` |
| [Merge Latents 🎥🅥🅗🅢](#node-30) | `VHS_MergeLatents` | 5 / 0 | `LATENT` · `INT` |

<a name="node-21"></a>

### VAE Decode Batched 🎥🅥🅗🅢

Workflow ID `VHS_VAEDecodeBatched` · Menu `Video Helper Suite 🎥🅥🅗🅢/batched nodes`

![VAE Decode Batched 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-021.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `samples` | `LATENT` | Latent samples |
| Required | `vae` | `VAE` | VAE |
| Required | `per_batch` | `INT` | Integer |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |

<a name="node-22"></a>

### VAE Encode Batched 🎥🅥🅗🅢

Workflow ID `VHS_VAEEncodeBatched` · Menu `Video Helper Suite 🎥🅥🅗🅢/batched nodes`

![VAE Encode Batched 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-022.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `pixels` | `IMAGE` | Image batch |
| Required | `vae` | `VAE` | VAE |
| Required | `per_batch` | `INT` | Integer |
| Output 1 | `LATENT` | `LATENT` | Latent samples |

<a name="node-23"></a>

### Get Image Count 🎥🅥🅗🅢

Workflow ID `VHS_GetImageCount` · Menu `Video Helper Suite 🎥🅥🅗🅢/image`

![Get Image Count 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-023.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `images` | `IMAGE` | Image batch |
| Output 1 | `count` | `INT` | Integer |

<a name="node-24"></a>

### Merge Images 🎥🅥🅗🅢

Workflow ID `VHS_MergeImages` · Menu `Video Helper Suite 🎥🅥🅗🅢/image`

![Merge Images 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-024.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `images_A` | `IMAGE` | Image batch |
| Required | `images_B` | `IMAGE` | Image batch |
| Required | `merge_strategy` | `COMBO` | Dropdown |
| Required | `scale_method` | `COMBO` | Dropdown |
| Required | `crop` | `COMBO` | Dropdown |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `count` | `INT` | Integer |

<a name="node-25"></a>

### Repeat Images 🎥🅥🅗🅢

Workflow ID `VHS_DuplicateImages` · Menu `Video Helper Suite 🎥🅥🅗🅢/image`

![Repeat Images 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-025.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `images` | `IMAGE` | Image batch |
| Required | `multiply_by` | `INT` | Integer |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `count` | `INT` | Integer |

<a name="node-26"></a>

### Select Every Nth Image 🎥🅥🅗🅢

Workflow ID `VHS_SelectEveryNthImage` · Menu `Video Helper Suite 🎥🅥🅗🅢/image`

![Select Every Nth Image 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-026.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `images` | `IMAGE` | Image batch |
| Required | `select_every_nth` | `INT` | Integer |
| Required | `skip_first_images` | `INT` | Integer |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |
| Output 2 | `count` | `INT` | Integer |

<a name="node-27"></a>

### Select Images 🎥🅥🅗🅢

Workflow ID `VHS_SelectImages` · Menu `Video Helper Suite 🎥🅥🅗🅢/image`

![Select Images 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-027.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `image` | `IMAGE` | Image batch |
| Required | `indexes` | `STRING` | Text |
| Required | `err_if_missing` | `BOOLEAN` | Boolean |
| Required | `err_if_empty` | `BOOLEAN` | Boolean |
| Output 1 | `IMAGE` | `IMAGE` | Image batch |

<a name="node-28"></a>

### Split Images 🎥🅥🅗🅢

Workflow ID `VHS_SplitImages` · Menu `Video Helper Suite 🎥🅥🅗🅢/image`

![Split Images 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-028.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `images` | `IMAGE` | Image batch |
| Required | `split_index` | `INT` | Integer |
| Output 1 | `IMAGE_A` | `IMAGE` | Image batch |
| Output 2 | `A_count` | `INT` | Integer |
| Output 3 | `IMAGE_B` | `IMAGE` | Image batch |
| Output 4 | `B_count` | `INT` | Integer |

<a name="node-29"></a>

### Get Latent Count 🎥🅥🅗🅢

Workflow ID `VHS_GetLatentCount` · Menu `Video Helper Suite 🎥🅥🅗🅢/latent`

![Get Latent Count 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-029.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `latents` | `LATENT` | Latent samples |
| Output 1 | `count` | `INT` | Integer |

<a name="node-30"></a>

### Merge Latents 🎥🅥🅗🅢

Workflow ID `VHS_MergeLatents` · Menu `Video Helper Suite 🎥🅥🅗🅢/latent`

![Merge Latents 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-030.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `latents_A` | `LATENT` | Latent samples |
| Required | `latents_B` | `LATENT` | Latent samples |
| Required | `merge_strategy` | `COMBO` | Dropdown |
| Required | `scale_method` | `COMBO` | Dropdown |
| Required | `crop` | `COMBO` | Dropdown |
| Output 1 | `LATENT` | `LATENT` | Latent samples |
| Output 2 | `count` | `INT` | Integer |

[Node index](nodes.md) · [Previous](ports-02.md) · [Next](ports-04.md)
