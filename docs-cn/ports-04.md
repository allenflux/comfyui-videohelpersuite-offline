# ComfyUI-VideoHelperSuite · 接线图册

[返回节点索引](../README.md#catalog)　·　[上一页](ports-03.md)

| 节点接线图 | 工作流 class_type | 必填 / 可选 | 输出类型 |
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

工作流标识 `VHS_DuplicateLatents`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/latent`

```mermaid
flowchart LR
    N["Repeat Latents"]
    A["latents · LATENT<br/>multiply_by · INT"] -->|必填| N
    N -->|输出| Z["LATENT<br/>count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `latents` | `LATENT` | 潜空间样本 |
| 必填 | `multiply_by` | `INT` | 整数 |
| 输出 1 | `LATENT` | `LATENT` | 潜空间样本 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-32"></a>

### Select Every Nth Latent 🎥🅥🅗🅢

工作流标识 `VHS_SelectEveryNthLatent`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/latent`

```mermaid
flowchart LR
    N["Select Every Nth Latent"]
    A["latents · LATENT<br/>select_every_nth · INT<br/>skip_first_latents · INT"] -->|必填| N
    N -->|输出| Z["LATENT<br/>count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `latents` | `LATENT` | 潜空间样本 |
| 必填 | `select_every_nth` | `INT` | 整数 |
| 必填 | `skip_first_latents` | `INT` | 整数 |
| 输出 1 | `LATENT` | `LATENT` | 潜空间样本 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-33"></a>

### Select Latents 🎥🅥🅗🅢

工作流标识 `VHS_SelectLatents`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/latent`

```mermaid
flowchart LR
    N["Select Latents"]
    A["latent · LATENT<br/>indexes · STRING<br/>err_if_missing · BOOLEAN<br/>err_if_empty · BOOLEAN"] -->|必填| N
    N -->|输出| Z["LATENT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `latent` | `LATENT` | 潜空间样本 |
| 必填 | `indexes` | `STRING` | 文本 |
| 必填 | `err_if_missing` | `BOOLEAN` | 布尔值 |
| 必填 | `err_if_empty` | `BOOLEAN` | 布尔值 |
| 输出 1 | `LATENT` | `LATENT` | 潜空间样本 |

<a name="node-34"></a>

### Split Latents 🎥🅥🅗🅢

工作流标识 `VHS_SplitLatents`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/latent`

```mermaid
flowchart LR
    N["Split Latents"]
    A["latents · LATENT<br/>split_index · INT"] -->|必填| N
    N -->|输出| Z["LATENT_A · LATENT<br/>A_count · INT<br/>LATENT_B · LATENT<br/>B_count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `latents` | `LATENT` | 潜空间样本 |
| 必填 | `split_index` | `INT` | 整数 |
| 输出 1 | `LATENT_A` | `LATENT` | 潜空间样本 |
| 输出 2 | `A_count` | `INT` | 整数 |
| 输出 3 | `LATENT_B` | `LATENT` | 潜空间样本 |
| 输出 4 | `B_count` | `INT` | 整数 |

<a name="node-35"></a>

### Get Mask Count 🎥🅥🅗🅢

工作流标识 `VHS_GetMaskCount`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/mask`

```mermaid
flowchart LR
    N["Get Mask Count"]
    A["mask · MASK"] -->|必填| N
    N -->|输出| Z["count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `mask` | `MASK` | 遮罩 |
| 输出 1 | `count` | `INT` | 整数 |

<a name="node-36"></a>

### Merge Masks 🎥🅥🅗🅢

工作流标识 `VHS_MergeMasks`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/mask`

```mermaid
flowchart LR
    N["Merge Masks"]
    A["mask_A · MASK<br/>mask_B · MASK<br/>merge_strategy · COMBO<br/>scale_method · COMBO<br/>另有 1 项"] -->|必填| N
    N -->|输出| Z["MASK<br/>count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `mask_A` | `MASK` | 遮罩 |
| 必填 | `mask_B` | `MASK` | 遮罩 |
| 必填 | `merge_strategy` | `COMBO` | 下拉选项 |
| 必填 | `scale_method` | `COMBO` | 下拉选项 |
| 必填 | `crop` | `COMBO` | 下拉选项 |
| 输出 1 | `MASK` | `MASK` | 遮罩 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-37"></a>

### Repeat Masks 🎥🅥🅗🅢

工作流标识 `VHS_DuplicateMasks`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/mask`

```mermaid
flowchart LR
    N["Repeat Masks"]
    A["mask · MASK<br/>multiply_by · INT"] -->|必填| N
    N -->|输出| Z["MASK<br/>count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `mask` | `MASK` | 遮罩 |
| 必填 | `multiply_by` | `INT` | 整数 |
| 输出 1 | `MASK` | `MASK` | 遮罩 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-38"></a>

### Select Every Nth Mask 🎥🅥🅗🅢

工作流标识 `VHS_SelectEveryNthMask`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/mask`

```mermaid
flowchart LR
    N["Select Every Nth Mask"]
    A["mask · MASK<br/>select_every_nth · INT<br/>skip_first_masks · INT"] -->|必填| N
    N -->|输出| Z["MASK<br/>count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `mask` | `MASK` | 遮罩 |
| 必填 | `select_every_nth` | `INT` | 整数 |
| 必填 | `skip_first_masks` | `INT` | 整数 |
| 输出 1 | `MASK` | `MASK` | 遮罩 |
| 输出 2 | `count` | `INT` | 整数 |

<a name="node-39"></a>

### Select Masks 🎥🅥🅗🅢

工作流标识 `VHS_SelectMasks`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/mask`

```mermaid
flowchart LR
    N["Select Masks"]
    A["mask · MASK<br/>indexes · STRING<br/>err_if_missing · BOOLEAN<br/>err_if_empty · BOOLEAN"] -->|必填| N
    N -->|输出| Z["MASK"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `mask` | `MASK` | 遮罩 |
| 必填 | `indexes` | `STRING` | 文本 |
| 必填 | `err_if_missing` | `BOOLEAN` | 布尔值 |
| 必填 | `err_if_empty` | `BOOLEAN` | 布尔值 |
| 输出 1 | `MASK` | `MASK` | 遮罩 |

<a name="node-40"></a>

### Split Masks 🎥🅥🅗🅢

工作流标识 `VHS_SplitMasks`　·　菜单 `Video Helper Suite 🎥🅥🅗🅢/mask`

```mermaid
flowchart LR
    N["Split Masks"]
    A["mask · MASK<br/>split_index · INT"] -->|必填| N
    N -->|输出| Z["MASK_A · MASK<br/>A_count · INT<br/>MASK_B · MASK<br/>B_count · INT"]
    style N fill:#ede9fe,stroke:#8b5cf6,color:#4c1d95
    style A fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    style Z fill:#ccfbf1,stroke:#0d9488,color:#134e4a
```

| 方向 | 端口或参数 | 数据类型 | 说明或取值 |
|:---|:---|:---|:---|
| 必填 | `mask` | `MASK` | 遮罩 |
| 必填 | `split_index` | `INT` | 整数 |
| 输出 1 | `MASK_A` | `MASK` | 遮罩 |
| 输出 2 | `A_count` | `INT` | 整数 |
| 输出 3 | `MASK_B` | `MASK` | 遮罩 |
| 输出 4 | `B_count` | `INT` | 整数 |

[返回节点索引](../README.md#catalog)　·　[上一页](ports-03.md)
