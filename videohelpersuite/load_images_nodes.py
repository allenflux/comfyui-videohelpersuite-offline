import hashlib
import itertools
import os
import numpy as np
import torch
from PIL import Image, ImageOps

import folder_paths
from comfy.k_diffusion.utils import FolderOfImages
from comfy.utils import ProgressBar, common_upscale
from .._offline_memory import check_allocation, checked_mul
from .logger import logger
from .utils import (
    BIGMAX,
    calculate_file_hash,
    get_sorted_dir_files_from_directory,
    strip_path,
)


def is_changed_load_images(
    directory: str,
    image_load_cap: int = 0,
    skip_first_images: int = 0,
    select_every_nth: int = 1,
    **kwargs,
):
    if not os.path.isdir(directory):
        return False

    dir_files = get_sorted_dir_files_from_directory(
        directory, skip_first_images, select_every_nth, FolderOfImages.IMG_EXTENSIONS
    )
    if image_load_cap != 0:
        dir_files = dir_files[:image_load_cap]

    m = hashlib.sha256()
    for filepath in dir_files:
        m.update(calculate_file_hash(filepath).encode())
    return m.digest().hex()


def validate_load_images(directory: str):
    if not os.path.isdir(directory):
        return f"Directory '{directory}' cannot be found."
    dir_files = os.listdir(directory)
    if len(dir_files) == 0:
        return f"No files in directory '{directory}'."
    return True


def _exif_size(img: Image.Image) -> tuple[int, int]:
    """Return post-EXIF-orientation (width, height) without decoding full pixel data."""
    w, h = img.size
    try:
        exif = img.getexif()
        orientation = exif.get(274) if exif else None
        if orientation in (5, 6, 7, 8):
            return (h, w)
    except Exception:
        pass
    return (w, h)


def images_generator(
    directory: str,
    image_load_cap: int = 0,
    skip_first_images: int = 0,
    select_every_nth: int = 1,
    meta_batch=None,
    unique_id=None,
):
    if not os.path.isdir(directory):
        raise FileNotFoundError(f"Directory '{directory}' cannot be found.")
    dir_files = get_sorted_dir_files_from_directory(
        directory, skip_first_images, select_every_nth, FolderOfImages.IMG_EXTENSIONS
    )

    if len(dir_files) == 0:
        raise FileNotFoundError(f"No files in directory '{directory}'.")
    if image_load_cap > 0:
        dir_files = dir_files[:image_load_cap]

    sizes = {}
    has_alpha = False
    for image_path in dir_files:
        with Image.open(image_path) as img:
            has_alpha |= "A" in img.getbands()
            sz = _exif_size(img)
            sizes[sz] = sizes.get(sz, 0) + 1

    size = max(sizes.items(), key=lambda x: x[1])[0]
    total_images = len(dir_files)
    yield size[0], size[1], has_alpha, total_images

    iformat = "RGBA" if has_alpha else "RGB"

    def load_image(file_path):
        with Image.open(file_path) as raw:
            img = ImageOps.exif_transpose(raw)
            if img.mode != iformat:
                img = img.convert(iformat)
            arr = np.array(img, dtype=np.float32)
        torch.from_numpy(arr).div_(255.0)
        if arr.shape[0] != size[1] or arr.shape[1] != size[0]:
            t = torch.from_numpy(arr).movedim(-1, 0).unsqueeze(0)
            t = common_upscale(t, size[0], size[1], "lanczos", "center")
            arr = t.squeeze(0).movedim(0, -1).numpy()
        if has_alpha:
            arr[:, :, -1] = 1.0 - arr[:, :, -1]
        return arr

    processed_images = 0
    pbar = ProgressBar(total_images)
    prev_image = None
    images_iter = map(load_image, dir_files)
    try:
        prev_image = next(images_iter)
        while True:
            next_image = next(images_iter)
            yield prev_image
            processed_images += 1
            pbar.update_absolute(processed_images, total_images)
            prev_image = next_image
    except StopIteration:
        pass
    if meta_batch is not None:
        meta_batch.inputs.pop(unique_id, None)
        meta_batch.has_closed_inputs = True
    if prev_image is not None:
        yield prev_image


def load_images(
    directory: str,
    image_load_cap: int = 0,
    skip_first_images: int = 0,
    select_every_nth: int = 1,
    meta_batch=None,
    unique_id=None,
):
    if meta_batch is None or unique_id not in meta_batch.inputs:
        gen = images_generator(
            directory, image_load_cap, skip_first_images, select_every_nth, meta_batch, unique_id
        )
        (width, height, has_alpha, total_images) = next(gen)
        remaining = total_images
        if meta_batch is not None:
            meta_batch.inputs[unique_id] = [gen, width, height, has_alpha, remaining]
            meta_batch.total_frames = min(meta_batch.total_frames, total_images)
    else:
        entry = meta_batch.inputs[unique_id]
        gen, width, height, has_alpha, remaining = entry

    expected_count = min(remaining, meta_batch.frames_per_batch) if meta_batch is not None else remaining
    if expected_count <= 0:
        raise FileNotFoundError(f"No images could be loaded from directory '{directory}'.")

    # Preflight exact RAM needed for output tensors + 2 single-frame working buffers
    channels = 4 if has_alpha else 3
    img_bytes = checked_mul(expected_count, height, width, 3, 4)
    mask_bytes = (
        checked_mul(expected_count, height, width, 4)
        if has_alpha
        else checked_mul(expected_count, 64, 64, 4)
    )
    frame_work_bytes = checked_mul(2, height, width, channels, 4)
    check_allocation(
        img_bytes + mask_bytes + frame_work_bytes,
        torch.device("cpu"),
        "VHS LoadImages",
    )

    frame_iter = itertools.islice(gen, expected_count) if meta_batch is not None else gen
    images = torch.empty((expected_count, height, width, 3), dtype=torch.float32, device="cpu")
    masks = (
        torch.empty((expected_count, height, width), dtype=torch.float32, device="cpu")
        if has_alpha
        else None
    )

    loaded = 0
    try:
        for frame in frame_iter:
            if loaded >= expected_count:
                break
            t = torch.from_numpy(frame)
            if has_alpha:
                images[loaded] = t[:, :, :3]
                masks[loaded] = t[:, :, 3]
            else:
                images[loaded] = t
            loaded += 1
    finally:
        if meta_batch is None:
            gen.close()
        elif unique_id in meta_batch.inputs:
            meta_batch.inputs[unique_id][4] = max(0, remaining - loaded)

    if loaded == 0:
        raise FileNotFoundError(f"No images could be loaded from directory '{directory}'.")
    if loaded < expected_count:
        images = images[:loaded].contiguous()
        if masks is not None:
            masks = masks[:loaded].contiguous()
    if masks is None:
        masks = torch.zeros((loaded, 64, 64), dtype=torch.float32, device="cpu")
    return images, masks, loaded


class LoadImagesFromDirectoryUpload:
    @classmethod
    def INPUT_TYPES(s):
        input_dir = folder_paths.get_input_directory()
        directories = []
        if os.path.isdir(input_dir):
            for item in os.listdir(input_dir):
                if not os.path.isfile(os.path.join(input_dir, item)) and item != "clipspace":
                    directories.append(item)
        return {
            "required": {
                "directory": (sorted(directories),),
            },
            "optional": {
                "image_load_cap": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
                "skip_first_images": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
                "meta_batch": ("VHS_BatchManager",),
            },
            "hidden": {"unique_id": "UNIQUE_ID"},
        }

    RETURN_TYPES = ("IMAGE", "MASK", "INT")
    RETURN_NAMES = ("IMAGE", "MASK", "frame_count")
    FUNCTION = "load_images"
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"

    def load_images(self, directory: str, **kwargs):
        directory = folder_paths.get_annotated_filepath(strip_path(directory))
        return load_images(directory, **kwargs)

    @classmethod
    def IS_CHANGED(s, directory: str, **kwargs):
        directory = folder_paths.get_annotated_filepath(strip_path(directory))
        return is_changed_load_images(directory, **kwargs)

    @classmethod
    def VALIDATE_INPUTS(s, directory: str, **kwargs):
        directory = folder_paths.get_annotated_filepath(strip_path(directory))
        return validate_load_images(directory)


class LoadImagesFromDirectoryPath:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "directory": ("STRING", {"placeholder": "X://path/to/images", "vhs_path_extensions": []}),
            },
            "optional": {
                "image_load_cap": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
                "skip_first_images": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
                "meta_batch": ("VHS_BatchManager",),
            },
            "hidden": {"unique_id": "UNIQUE_ID"},
        }

    RETURN_TYPES = ("IMAGE", "MASK", "INT")
    RETURN_NAMES = ("IMAGE", "MASK", "frame_count")
    FUNCTION = "load_images"
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢"

    def load_images(self, directory: str, **kwargs):
        directory = strip_path(directory)
        if directory is None or validate_load_images(directory) != True:
            raise ValueError(f"directory is not valid: {directory}")
        return load_images(directory, **kwargs)

    @classmethod
    def IS_CHANGED(s, directory: str, **kwargs):
        if directory is None:
            return "input"
        return is_changed_load_images(directory, **kwargs)

    @classmethod
    def VALIDATE_INPUTS(s, directory: str, **kwargs):
        if directory is None:
            return True
        return validate_load_images(strip_path(directory))
