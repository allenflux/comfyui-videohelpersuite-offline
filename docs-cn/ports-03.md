# VideoHelperSuite · 接线图册

[返回节点索引](../README.md#catalog)　·　[上一页](ports-02.md)　·　[下一页](ports-04.md)

| 节点接线图 | 工作流 class_type | 必填 / 可选 | 输出类型 |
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

工作流标识 `VHS_VAEDecodeBatched`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/batched nodes`

![VAE Decode Batched 🎥🅥🅗🅢 · 接线图](art/node-021.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `samples` | `LATENT` | 潜空间样本 |
| 必填 | `vae` | `VAE` | 图像编解码器 |
| 必填 | `per_batch` | `INT` | 整数 |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |

<a name="node-22"></a>

### VAE Encode Batched 🎥🅥🅗🅢

工作流标识 `VHS_VAEEncodeBatched`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/batched nodes`

![VAE Encode Batched 🎥🅥🅗🅢 · 接线图](art/node-022.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `pixels` | `IMAGE` | 图像批次 |
| 必填 | `vae` | `VAE` | 图像编解码器 |
| 必填 | `per_batch` | `INT` | 整数 |
| 输出 1 | `LATENT` | `LATENT` | 潜空间样本 |

<a name="node-23"></a>

### Get Image Count 🎥🅥🅗🅢

工作流标识 `VHS_GetImageCount`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/image`

![Get Image Count 🎥🅥🅗🅢 · 接线图](art/node-023.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `images` | `IMAGE` | 图像批次 |
| 输出 1 | `count` | `INT` | 整数 |

<a name="node-24"></a>

### Merge Images 🎥🅥🅗🅢

工作流标识 `VHS_MergeImages`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/image`

![Merge Images 🎥🅥🅗🅢 · 接线图](art/node-024.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `images_A` | `IMAGE` | 图像批次 |
| 必填 | `images_B` | `IMAGE` | 图像批次 |
| 必填 | `merge_strategy` | `COMBO` | 下拉选项 |
| 必填 | `scale_method` | `COMBO` | 下拉选项 |
| 必填 | `crop` | `COMBO` | 下拉选项 |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-25"></a>

### Repeat Images 🎥🅥🅗🅢

工作流标识 `VHS_DuplicateImages`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/image`

![Repeat Images 🎥🅥🅗🅢 · 接线图](art/node-025.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `images` | `IMAGE` | 图像批次 |
| 必填 | `multiply_by` | `INT` | 整数 |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-26"></a>

### Select Every Nth Image 🎥🅥🅗🅢

工作流标识 `VHS_SelectEveryNthImage`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/image`

![Select Every Nth Image 🎥🅥🅗🅢 · 接线图](art/node-026.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `images` | `IMAGE` | 图像批次 |
| 必填 | `select_every_nth` | `INT` | 整数 |
| 必填 | `skip_first_images` | `INT` | 整数 |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-27"></a>

### Select Images 🎥🅥🅗🅢

工作流标识 `VHS_SelectImages`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/image`

![Select Images 🎥🅥🅗🅢 · 接线图](art/node-027.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `image` | `IMAGE` | 图像批次 |
| 必填 | `indexes` | `STRING` | 文本 |
| 必填 | `err_if_missing` | `BOOLEAN` | 布尔值 |
| 必填 | `err_if_empty` | `BOOLEAN` | 布尔值 |
| 输出 1 | `IMAGE` | `IMAGE` | 图像批次 |

<a name="node-28"></a>

### Split Images 🎥🅥🅗🅢

工作流标识 `VHS_SplitImages`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/image`

![Split Images 🎥🅥🅗🅢 · 接线图](art/node-028.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `images` | `IMAGE` | 图像批次 |
| 必填 | `split_index` | `INT` | 整数 |
| 输出 1 | `IMAGE_A` | `IMAGE` | 图像批次 |
| 输出 2 | `A_count` | `INT` | 整数 |
| 输出 3 | `IMAGE_B` | `IMAGE` | 图像批次 |
| 输出 4 | `B_count` | `INT` | 整数 |

<a name="node-29"></a>

### Get Latent Count 🎥🅥🅗🅢

工作流标识 `VHS_GetLatentCount`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/latent`

![Get Latent Count 🎥🅥🅗🅢 · 接线图](art/node-029.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `latents` | `LATENT` | 潜空间样本 |
| 输出 1 | `count` | `INT` | 整数 |

<a name="node-30"></a>

### Merge Latents 🎥🅥🅗🅢

工作流标识 `VHS_MergeLatents`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/latent`

![Merge Latents 🎥🅥🅗🅢 · 接线图](art/node-030.svg)

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `latents_A` | `LATENT` | 潜空间样本 |
| 必填 | `latents_B` | `LATENT` | 潜空间样本 |
| 必填 | `merge_strategy` | `COMBO` | 下拉选项 |
| 必填 | `scale_method` | `COMBO` | 下拉选项 |
| 必填 | `crop` | `COMBO` | 下拉选项 |
| 输出 1 | `LATENT` | `LATENT` | 潜空间样本 |
| 输出 2 | `count` | `INT` | 整数 |

[返回节点索引](../README.md#catalog)　·　[上一页](ports-02.md)　·　[下一页](ports-04.md)
