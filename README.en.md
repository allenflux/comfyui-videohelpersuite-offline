# VideoHelperSuite

[简体中文](README.md) · English

## About

Read video as image batches, process long clips in sections, and combine the resulting frames with an audio track.

**Features**

- Chunked video loading with `frames_per_batch`
- Frame rate and sampling controls with original audio support
- Loop count and ping-pong playback on export

<details>
<summary>Supported options for common parameters</summary>

- [Load Video (Upload) 🎥🅥🅗🅢](docs-en/ports-01.md#node-5) · `format`  
  `None` · `AnimateDiff` · `Mochi` · `LTXV` · `Hunyuan` · `Cosmos` · `Wan` · `H3`

</details>

<a name="catalog"></a>

[Browse all 40 nodes and wiring diagrams](docs-en/nodes.md)

## Examples

<details>
<summary>Keep the original audio in a video edit</summary>

1. Read video at the chosen frame rate.
2. Process frames in batches.
3. Reconnect the original audio track.
4. Combine the frames into a video.

Nodes · [Load Video (Upload) 🎥🅥🅗🅢](docs-en/ports-01.md#node-5) · [Meta Batch Manager 🎥🅥🅗🅢](docs-en/ports-01.md#node-8) · [Video Combine 🎥🅥🅗🅢](docs-en/ports-02.md#node-13)

![Keep the original audio in a video edit (Chinese diagram)](docs-cn/art/workflow.svg)

![Load Video (Upload) 🎥🅥🅗🅢 wiring diagram](docs-cn/art/node-005.svg)

</details>

<details>
<summary>Count frames after duplication</summary>

Repeat a two-frame batch with `multiply_by` set to `3`, then count its frames.

Example node · [Repeat Images 🎥🅥🅗🅢](docs-en/ports-03.md#node-25)

![Count frames after duplication](docs-cn/art/node-025.svg)

</details>

## ComfyUI workflow

[Count frames after duplication · API JSON](https://github.com/allenflux/comfyui-workflow-checks/blob/main/workflows/104-frame-count.json)

The preview should contain `6`.

<a name="install"></a>

## Installation

Install [ComfyUI](https://github.com/Comfy-Org/ComfyUI) and `comfy-cli`, then configure the CLI to use the registry that hosts this version.

```bash
comfy node install comfyui-videohelpersuite-offline@1.8.1 --mode local --no-deps --exit-on-fail
```

`--no-deps` skips dependency installation. The package uses the libraries in the image and the bundle. Restart ComfyUI, double-click the canvas and search for `Load Video (Upload) 🎥🅥🅗🅢`.

Reference environment · Linux x86_64 · Python 3.12 · ComfyUI 0.48.1

---

[Packaging](PACKAGING.md) · [License](LICENSE) · [Original documentation](README.md#original)
