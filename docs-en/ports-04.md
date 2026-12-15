# VideoHelperSuite · Node reference

[Node index](nodes.md) · [Previous](ports-03.md)

| Node | Workflow ID (class_type) | Required / optional | Outputs |
|:---|:---|---:|:---|
| [Repeat Latents 🎥🅥🅗🅢](#node-31) | `VHS_DuplicateLatents` | 2 / 0 | `LATENT` · `INT` |
| [Select Every Nth Latent 🎥🅥🅗🅢](#node-32) | `VHS_SelectEveryNthLatent` | 3 / 0 | `LATENT` · `INT` |
| [Select Latents 🎥🅥🅗🅢](#node-33) | `VHS_SelectLatents` | 4 / 0 | `LATENT` |
| [Split Latents 🎥🅥🅗🅢](#node-34) | `VHS_SplitLatents` | 2 / 0 | `LATENT` · `INT` |
| [Get Mask Count 🎥🅥🅗🅢](#node-35) | `VHS_GetMaskCount` | 1 / 0 | `INT` |
| [Merge Masks 🎥🅥🅗🅢](#node-36) | `VHS_MergeMasks` | 5 / 0 | `MASK` · `INT` |
| [Repeat Masks 🎥🅥🅗🅢](#node-37) | `VHS_DuplicateMasks` | 2 / 0 | `MASK` · `INT` |
| [Select Every Nth Mask 🎥🅥🅗🅢](#node-38) | `VHS_SelectEveryNthMask` | 3 / 0 | `MASK` · `INT` |
| [Select Masks 🎥🅥🅗🅢](#node-39) | `VHS_SelectMasks` | 4 / 0 | `MASK` |
| [Split Masks 🎥🅥🅗🅢](#node-40) | `VHS_SplitMasks` | 2 / 0 | `MASK` · `INT` |

<a name="node-31"></a>

### Repeat Latents 🎥🅥🅗🅢

Workflow ID `VHS_DuplicateLatents` · Menu `Video Helper Suite 🎥🅥🅗🅢/latent`

![Repeat Latents 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-031.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `latents` | `LATENT` | Latent samples |
| Required | `multiply_by` | `INT` | Integer |
| Output 1 | `LATENT` | `LATENT` | Latent samples |
| Output 2 | `count` | `INT` | Integer |

<a name="node-32"></a>

### Select Every Nth Latent 🎥🅥🅗🅢

Workflow ID `VHS_SelectEveryNthLatent` · Menu `Video Helper Suite 🎥🅥🅗🅢/latent`

![Select Every Nth Latent 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-032.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `latents` | `LATENT` | Latent samples |
| Required | `select_every_nth` | `INT` | Integer |
| Required | `skip_first_latents` | `INT` | Integer |
| Output 1 | `LATENT` | `LATENT` | Latent samples |
| Output 2 | `count` | `INT` | Integer |

<a name="node-33"></a>

### Select Latents 🎥🅥🅗🅢

Workflow ID `VHS_SelectLatents` · Menu `Video Helper Suite 🎥🅥🅗🅢/latent`

![Select Latents 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-033.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `latent` | `LATENT` | Latent samples |
| Required | `indexes` | `STRING` | Text |
| Required | `err_if_missing` | `BOOLEAN` | Boolean |
| Required | `err_if_empty` | `BOOLEAN` | Boolean |
| Output 1 | `LATENT` | `LATENT` | Latent samples |

<a name="node-34"></a>

### Split Latents 🎥🅥🅗🅢

Workflow ID `VHS_SplitLatents` · Menu `Video Helper Suite 🎥🅥🅗🅢/latent`

![Split Latents 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-034.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `latents` | `LATENT` | Latent samples |
| Required | `split_index` | `INT` | Integer |
| Output 1 | `LATENT_A` | `LATENT` | Latent samples |
| Output 2 | `A_count` | `INT` | Integer |
| Output 3 | `LATENT_B` | `LATENT` | Latent samples |
| Output 4 | `B_count` | `INT` | Integer |

<a name="node-35"></a>

### Get Mask Count 🎥🅥🅗🅢

Workflow ID `VHS_GetMaskCount` · Menu `Video Helper Suite 🎥🅥🅗🅢/mask`

![Get Mask Count 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-035.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `mask` | `MASK` | Mask |
| Output 1 | `count` | `INT` | Integer |

<a name="node-36"></a>

### Merge Masks 🎥🅥🅗🅢

Workflow ID `VHS_MergeMasks` · Menu `Video Helper Suite 🎥🅥🅗🅢/mask`

![Merge Masks 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-036.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `mask_A` | `MASK` | Mask |
| Required | `mask_B` | `MASK` | Mask |
| Required | `merge_strategy` | `COMBO` | Dropdown |
| Required | `scale_method` | `COMBO` | Dropdown |
| Required | `crop` | `COMBO` | Dropdown |
| Output 1 | `MASK` | `MASK` | Mask |
| Output 2 | `count` | `INT` | Integer |

<a name="node-37"></a>

### Repeat Masks 🎥🅥🅗🅢

Workflow ID `VHS_DuplicateMasks` · Menu `Video Helper Suite 🎥🅥🅗🅢/mask`

![Repeat Masks 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-037.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `mask` | `MASK` | Mask |
| Required | `multiply_by` | `INT` | Integer |
| Output 1 | `MASK` | `MASK` | Mask |
| Output 2 | `count` | `INT` | Integer |

<a name="node-38"></a>

### Select Every Nth Mask 🎥🅥🅗🅢

Workflow ID `VHS_SelectEveryNthMask` · Menu `Video Helper Suite 🎥🅥🅗🅢/mask`

![Select Every Nth Mask 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-038.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `mask` | `MASK` | Mask |
| Required | `select_every_nth` | `INT` | Integer |
| Required | `skip_first_masks` | `INT` | Integer |
| Output 1 | `MASK` | `MASK` | Mask |
| Output 2 | `count` | `INT` | Integer |

<a name="node-39"></a>

### Select Masks 🎥🅥🅗🅢

Workflow ID `VHS_SelectMasks` · Menu `Video Helper Suite 🎥🅥🅗🅢/mask`

![Select Masks 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-039.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `mask` | `MASK` | Mask |
| Required | `indexes` | `STRING` | Text |
| Required | `err_if_missing` | `BOOLEAN` | Boolean |
| Required | `err_if_empty` | `BOOLEAN` | Boolean |
| Output 1 | `MASK` | `MASK` | Mask |

<a name="node-40"></a>

### Split Masks 🎥🅥🅗🅢

Workflow ID `VHS_SplitMasks` · Menu `Video Helper Suite 🎥🅥🅗🅢/mask`

![Split Masks 🎥🅥🅗🅢 · wiring diagram](../docs-cn/art/node-040.svg)

| Direction | Port or parameter | Type | Values or description |
|:---|:---|:---|:---|
| Required | `mask` | `MASK` | Mask |
| Required | `split_index` | `INT` | Integer |
| Output 1 | `MASK_A` | `MASK` | Mask |
| Output 2 | `A_count` | `INT` | Integer |
| Output 3 | `MASK_B` | `MASK` | Mask |
| Output 4 | `B_count` | `INT` | Integer |

[Node index](nodes.md) · [Previous](ports-03.md)
