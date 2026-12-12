import torch
from torch import Tensor

import comfy.utils

from .._offline_memory import check_allocation, checked_mul, tensor_bytes
from .utils import BIGMAX, BIGMIN, convert_str_to_indexes, select_indexes, select_indexes_from_str


class MergeStrategies:
    MATCH_A = "match A"
    MATCH_B = "match B"
    MATCH_SMALLER = "match smaller"
    MATCH_LARGER = "match larger"

    list_all = [MATCH_A, MATCH_B, MATCH_SMALLER, MATCH_LARGER]


class ScaleMethods:
    NEAREST_EXACT = "nearest-exact"
    BILINEAR = "bilinear"
    AREA = "area"
    BICUBIC = "bicubic"
    BISLERP = "bislerp"

    list_all = [NEAREST_EXACT, BILINEAR, AREA, BICUBIC, BISLERP]


class CropMethods:
    DISABLED = "disabled"
    CENTER = "center"

    list_all = [DISABLED, CENTER]


def _choose_template_a(a_size: int, b_size: int, merge_strategy: str) -> bool:
    if merge_strategy == MergeStrategies.MATCH_A:
        return True
    if merge_strategy == MergeStrategies.MATCH_B:
        return False
    if merge_strategy == MergeStrategies.MATCH_SMALLER:
        return a_size <= b_size
    if merge_strategy == MergeStrategies.MATCH_LARGER:
        return a_size > b_size
    return True


class SplitLatents:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "latents": ("LATENT",),
                "split_index": ("INT", {"default": 0, "step": 1, "min": BIGMIN, "max": BIGMAX}),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/latent"

    RETURN_TYPES = ("LATENT", "INT", "LATENT", "INT")
    RETURN_NAMES = ("LATENT_A", "A_count", "LATENT_B", "B_count")
    FUNCTION = "split_latents"

    def split_latents(self, latents: dict[str, Tensor], split_index: int):
        latents_len = len(latents["samples"])
        group_a = latents.copy()
        group_b = latents.copy()
        for key, val in latents.items():
            if isinstance(val, Tensor) and len(val) == latents_len:
                group_a[key] = latents[key][:split_index]
                group_b[key] = latents[key][split_index:]
        return (group_a, group_a["samples"].size(0), group_b, group_b["samples"].size(0))


class SplitImages:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),
                "split_index": ("INT", {"default": 0, "step": 1, "min": BIGMIN, "max": BIGMAX}),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/image"

    RETURN_TYPES = ("IMAGE", "INT", "IMAGE", "INT")
    RETURN_NAMES = ("IMAGE_A", "A_count", "IMAGE_B", "B_count")
    FUNCTION = "split_images"

    def split_images(self, images: Tensor, split_index: int):
        group_a = images[:split_index]
        group_b = images[split_index:]
        return (group_a, group_a.size(0), group_b, group_b.size(0))


class SplitMasks:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "mask": ("MASK",),
                "split_index": ("INT", {"default": 0, "step": 1, "min": BIGMIN, "max": BIGMAX}),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/mask"

    RETURN_TYPES = ("MASK", "INT", "MASK", "INT")
    RETURN_NAMES = ("MASK_A", "A_count", "MASK_B", "B_count")
    FUNCTION = "split_masks"

    def split_masks(self, mask: Tensor, split_index: int):
        group_a = mask[:split_index]
        group_b = mask[split_index:]
        return (group_a, group_a.size(0), group_b, group_b.size(0))


class MergeLatents:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "latents_A": ("LATENT",),
                "latents_B": ("LATENT",),
                "merge_strategy": (MergeStrategies.list_all,),
                "scale_method": (ScaleMethods.list_all,),
                "crop": (CropMethods.list_all,),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/latent"

    RETURN_TYPES = ("LATENT", "INT")
    RETURN_NAMES = ("LATENT", "count")
    FUNCTION = "merge"

    def merge(self, latents_A: dict, latents_B: dict, merge_strategy: str, scale_method: str, crop: str):
        a = latents_A["samples"]
        b = latents_B["samples"]
        target_device = a.device
        elem_size = max(a.element_size(), b.element_size())

        if a.shape[3] != b.shape[3] or a.shape[2] != b.shape[2]:
            use_a = _choose_template_a(a.shape[3] * a.shape[2], b.shape[3] * b.shape[2], merge_strategy)
            target_h = a.shape[2] if use_a else b.shape[2]
            target_w = a.shape[3] if use_a else b.shape[3]
            scaled_batch = b.shape[0] if use_a else a.shape[0]
            scaled_c = b.shape[1] if use_a else a.shape[1]
            scale_bytes = checked_mul(scaled_batch, scaled_c, target_h, target_w, elem_size)
            cat_bytes = checked_mul(a.shape[0] + b.shape[0], a.shape[1], target_h, target_w, elem_size)
            check_allocation(scale_bytes + cat_bytes, target_device, "VHS MergeLatents")
            if use_a:
                b = comfy.utils.common_upscale(b, target_w, target_h, scale_method, crop)
            else:
                a = comfy.utils.common_upscale(a, target_w, target_h, scale_method, crop)
        else:
            cat_bytes = checked_mul(a.shape[0] + b.shape[0], *a.shape[1:], elem_size)
            check_allocation(cat_bytes, target_device, "VHS MergeLatents")

        merged = {"samples": torch.cat([a, b], dim=0)}
        return (merged, len(merged["samples"]))


class MergeImages:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images_A": ("IMAGE",),
                "images_B": ("IMAGE",),
                "merge_strategy": (MergeStrategies.list_all,),
                "scale_method": (ScaleMethods.list_all,),
                "crop": (CropMethods.list_all,),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/image"

    RETURN_TYPES = ("IMAGE", "INT")
    RETURN_NAMES = ("IMAGE", "count")
    FUNCTION = "merge"

    def merge(self, images_A: Tensor, images_B: Tensor, merge_strategy: str, scale_method: str, crop: str):
        target_device = images_A.device
        elem_size = max(images_A.element_size(), images_B.element_size())

        # IMAGE shape is (B, H, W, C). Check both H (dim 1) and W (dim 2).
        if images_A.shape[1] != images_B.shape[1] or images_A.shape[2] != images_B.shape[2]:
            use_a = _choose_template_a(
                images_A.shape[1] * images_A.shape[2],
                images_B.shape[1] * images_B.shape[2],
                merge_strategy,
            )
            target_h = images_A.shape[1] if use_a else images_B.shape[1]
            target_w = images_A.shape[2] if use_a else images_B.shape[2]
            channels = images_A.shape[3]
            scaled_batch = images_B.shape[0] if use_a else images_A.shape[0]
            # Account for rescaled tensor + final concatenated output
            scale_bytes = checked_mul(scaled_batch, target_h, target_w, channels, elem_size)
            cat_bytes = checked_mul(
                images_A.shape[0] + images_B.shape[0], target_h, target_w, channels, elem_size
            )
            check_allocation(scale_bytes + cat_bytes, target_device, "VHS MergeImages")

            if use_a:
                images_B = comfy.utils.common_upscale(
                    images_B.movedim(-1, 1), target_w, target_h, scale_method, crop
                ).movedim(1, -1)
            else:
                images_A = comfy.utils.common_upscale(
                    images_A.movedim(-1, 1), target_w, target_h, scale_method, crop
                ).movedim(1, -1)
        else:
            cat_bytes = checked_mul(
                images_A.shape[0] + images_B.shape[0], *images_A.shape[1:], elem_size
            )
            check_allocation(cat_bytes, target_device, "VHS MergeImages")

        all_images = torch.cat([images_A, images_B], dim=0)
        return (all_images, all_images.size(0))


class MergeMasks:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "mask_A": ("MASK",),
                "mask_B": ("MASK",),
                "merge_strategy": (MergeStrategies.list_all,),
                "scale_method": (ScaleMethods.list_all,),
                "crop": (CropMethods.list_all,),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/mask"

    RETURN_TYPES = ("MASK", "INT")
    RETURN_NAMES = ("MASK", "count")
    FUNCTION = "merge"

    def merge(self, mask_A: Tensor, mask_B: Tensor, merge_strategy: str, scale_method: str, crop: str):
        target_device = mask_A.device
        elem_size = max(mask_A.element_size(), mask_B.element_size())

        if mask_A.shape[2] != mask_B.shape[2] or mask_A.shape[1] != mask_B.shape[1]:
            use_a = _choose_template_a(
                mask_A.shape[2] * mask_A.shape[1],
                mask_B.shape[2] * mask_B.shape[1],
                merge_strategy,
            )
            target_h = mask_A.shape[1] if use_a else mask_B.shape[1]
            target_w = mask_A.shape[2] if use_a else mask_B.shape[2]
            scaled_batch = mask_B.shape[0] if use_a else mask_A.shape[0]
            scale_bytes = checked_mul(scaled_batch, target_h, target_w, elem_size)
            cat_bytes = checked_mul(mask_A.shape[0] + mask_B.shape[0], target_h, target_w, elem_size)
            check_allocation(scale_bytes + cat_bytes, target_device, "VHS MergeMasks")

            mask_A = torch.unsqueeze(mask_A, 1)
            mask_B = torch.unsqueeze(mask_B, 1)
            if use_a:
                mask_B = comfy.utils.common_upscale(mask_B, target_w, target_h, scale_method, crop)
            else:
                mask_A = comfy.utils.common_upscale(mask_A, target_w, target_h, scale_method, crop)
            mask_A = torch.squeeze(mask_A, 1)
            mask_B = torch.squeeze(mask_B, 1)
        else:
            cat_bytes = checked_mul(mask_A.shape[0] + mask_B.shape[0], *mask_A.shape[1:], elem_size)
            check_allocation(cat_bytes, target_device, "VHS MergeMasks")

        all_masks = torch.cat([mask_A, mask_B], dim=0)
        return (all_masks, all_masks.size(0))


class SelectEveryNthLatent:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "latents": ("LATENT",),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
                "skip_first_latents": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/latent"

    RETURN_TYPES = ("LATENT", "INT")
    RETURN_NAMES = ("LATENT", "count")
    FUNCTION = "select_latents"

    def select_latents(self, latents: dict[str, Tensor], select_every_nth: int, skip_first_latents: int):
        latents = latents.copy()
        latents_len = len(latents["samples"])
        for key, val in latents.items():
            if isinstance(val, Tensor) and len(val) == latents_len:
                latents[key] = val[skip_first_latents::select_every_nth]
        return (latents, latents["samples"].size(0))


class SelectEveryNthImage:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
                "skip_first_images": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/image"

    RETURN_TYPES = ("IMAGE", "INT")
    RETURN_NAMES = ("IMAGE", "count")
    FUNCTION = "select_images"

    def select_images(self, images: Tensor, select_every_nth: int, skip_first_images: int):
        sub_images = images[skip_first_images::select_every_nth]
        return (sub_images, sub_images.size(0))


class SelectEveryNthMask:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "mask": ("MASK",),
                "select_every_nth": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
                "skip_first_masks": ("INT", {"default": 0, "min": 0, "max": BIGMAX, "step": 1}),
            },
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/mask"

    RETURN_TYPES = ("MASK", "INT")
    RETURN_NAMES = ("MASK", "count")
    FUNCTION = "select_masks"

    def select_masks(self, mask: Tensor, select_every_nth: int, skip_first_masks: int):
        sub_mask = mask[skip_first_masks::select_every_nth]
        return (sub_mask, sub_mask.size(0))


class GetLatentCount:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"latents": ("LATENT",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/latent"
    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("count",)
    FUNCTION = "count_input"

    def count_input(self, latents: dict):
        return (latents["samples"].size(0),)


class GetImageCount:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"images": ("IMAGE",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/image"
    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("count",)
    FUNCTION = "count_input"

    def count_input(self, images: Tensor):
        return (images.size(0),)


class GetMaskCount:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"mask": ("MASK",)}}

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/mask"
    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("count",)
    FUNCTION = "count_input"

    def count_input(self, mask: Tensor):
        return (mask.size(0),)


class RepeatLatents:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "latents": ("LATENT",),
                "multiply_by": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/latent"
    RETURN_TYPES = ("LATENT", "INT")
    RETURN_NAMES = ("LATENT", "count")
    FUNCTION = "duplicate_input"

    def duplicate_input(self, latents: dict[str, Tensor], multiply_by: int):
        latents = latents.copy()
        latents_len = len(latents["samples"])
        total_by_device = {}
        for key, val in latents.items():
            if isinstance(val, Tensor) and len(val) == latents_len:
                req = checked_mul(multiply_by, tensor_bytes(val))
                total_by_device[val.device] = total_by_device.get(val.device, 0) + req
        for dev, req in total_by_device.items():
            check_allocation(req, dev, "VHS RepeatLatents")
        for key, val in latents.items():
            if isinstance(val, Tensor) and len(val) == latents_len:
                latents[key] = val.repeat((multiply_by,) + (1,) * (val.ndim - 1))
        return (latents, latents["samples"].size(0))


class RepeatImages:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),
                "multiply_by": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/image"
    RETURN_TYPES = ("IMAGE", "INT")
    RETURN_NAMES = ("IMAGE", "count")
    FUNCTION = "duplicate_input"

    def duplicate_input(self, images: Tensor, multiply_by: int):
        req = checked_mul(multiply_by, tensor_bytes(images))
        check_allocation(req, images.device, "VHS RepeatImages")
        new_images = images.repeat((multiply_by,) + (1,) * (images.ndim - 1))
        return (new_images, new_images.size(0))


class RepeatMasks:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "mask": ("MASK",),
                "multiply_by": ("INT", {"default": 1, "min": 1, "max": BIGMAX, "step": 1}),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/mask"
    RETURN_TYPES = ("MASK", "INT")
    RETURN_NAMES = ("MASK", "count")
    FUNCTION = "duplicate_input"

    def duplicate_input(self, mask: Tensor, multiply_by: int):
        req = checked_mul(multiply_by, tensor_bytes(mask))
        check_allocation(req, mask.device, "VHS RepeatMasks")
        new_mask = mask.repeat((multiply_by,) + (1,) * (mask.ndim - 1))
        return (new_mask, new_mask.size(0))


select_description = """Use comma-separated indexes to select items in the given order.
Supports negative indexes, python-style ranges (end index excluded),
as well as range step.

Acceptable entries (assuming 16 items provided, so idxs 0 to 15 exist):
0         -> Returns [0]
-1        -> Returns [15]
0, 1, 13  -> Returns [0, 1, 13]
0:5, 13   -> Returns [0, 1, 2, 3, 4, 13]
0:-1      -> Returns [0, 1, 2, ..., 13, 14]
0:5:-1    -> Returns [4, 3, 2, 1, 0]
0:5:2     -> Returns [0, 2, 4]
::-1     -> Returns [15, 14, 13, ..., 2, 1, 0]
"""


class SelectLatents:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "latent": ("LATENT",),
                "indexes": ("STRING", {"default": "0"}),
                "err_if_missing": ("BOOLEAN", {"default": True}),
                "err_if_empty": ("BOOLEAN", {"default": True}),
            },
        }

    DESCRIPTION = select_description
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/latent"
    RETURN_TYPES = ("LATENT",)
    FUNCTION = "select"

    def select(self, latent: dict[str, Tensor], indexes: str, err_if_missing: bool, err_if_empty: bool):
        latent = latent.copy()
        latents_len = len(latent["samples"])
        real_idxs = convert_str_to_indexes(indexes, latents_len, allow_missing=not err_if_missing)
        if err_if_empty and len(real_idxs) == 0:
            raise ValueError(f"Nothing was selected based on indexes found in '{indexes}'.")
        total_by_device = {}
        for key, val in latent.items():
            if isinstance(val, Tensor) and len(val) == latents_len and latents_len > 0:
                per_item = (val.numel() // latents_len) * val.element_size()
                total_by_device[val.device] = total_by_device.get(val.device, 0) + len(real_idxs) * per_item
        for dev, req in total_by_device.items():
            check_allocation(req, dev, "VHS SelectLatents")
        for key, val in latent.items():
            if isinstance(val, Tensor) and len(val) == latents_len:
                latent[key] = val[real_idxs]
        return (latent,)


class SelectImages:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("IMAGE",),
                "indexes": ("STRING", {"default": "0"}),
                "err_if_missing": ("BOOLEAN", {"default": True}),
                "err_if_empty": ("BOOLEAN", {"default": True}),
            },
        }

    DESCRIPTION = select_description
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/image"
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "select"

    def select(self, image: Tensor, indexes: str, err_if_missing: bool, err_if_empty: bool):
        to_return = select_indexes_from_str(
            input_obj=image,
            indexes=indexes,
            err_if_missing=err_if_missing,
            err_if_empty=err_if_empty,
        )
        return (to_return,)


class SelectMasks:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "mask": ("MASK",),
                "indexes": ("STRING", {"default": "0"}),
                "err_if_missing": ("BOOLEAN", {"default": True}),
                "err_if_empty": ("BOOLEAN", {"default": True}),
            },
        }

    DESCRIPTION = select_description
    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/mask"
    RETURN_TYPES = ("MASK",)
    FUNCTION = "select"

    def select(self, mask: Tensor, indexes: str, err_if_missing: bool, err_if_empty: bool):
        return (
            select_indexes_from_str(
                input_obj=mask,
                indexes=indexes,
                err_if_missing=err_if_missing,
                err_if_empty=err_if_empty,
            ),
        )
