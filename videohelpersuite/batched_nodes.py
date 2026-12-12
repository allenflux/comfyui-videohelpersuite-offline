import torch
from nodes import VAEEncode
from comfy.utils import ProgressBar

from .._offline_memory import check_allocation, checked_mul, tensor_bytes


class VAEDecodeBatched:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "samples": ("LATENT",),
                "vae": ("VAE",),
                "per_batch": ("INT", {"default": 16, "min": 1}),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/batched nodes"

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "decode"

    def decode(self, vae, samples, per_batch):
        latent_samples = samples["samples"]
        total_frames = latent_samples.shape[0]
        if total_frames == 0:
            return (torch.empty((0, 0, 0, 3), dtype=torch.float32),)

        # Estimate final decoded RGB float32 tensor size before decoding any frames.
        downscale_ratio = getattr(vae, "downscale_ratio", 8)
        est_h = latent_samples.shape[-2] * downscale_ratio
        est_w = latent_samples.shape[-1] * downscale_ratio
        est_total_bytes = checked_mul(total_frames, est_h, est_w, 3, 4)
        check_allocation(est_total_bytes, torch.device("cpu"), "VHS VAEDecodeBatched output")

        output = None
        offset = 0
        pbar = ProgressBar(total_frames)
        for start_idx in range(0, total_frames, per_batch):
            batch = vae.decode(latent_samples[start_idx : start_idx + per_batch])
            batch_len = batch.shape[0]
            if output is None:
                if total_frames == batch_len and start_idx == 0:
                    pbar.update(per_batch)
                    return (batch,)
                exact_bytes = checked_mul(
                    total_frames, *batch.shape[1:], batch.element_size()
                )
                check_allocation(exact_bytes, batch.device, "VHS VAEDecodeBatched output")
                output = torch.empty(
                    (total_frames, *batch.shape[1:]),
                    dtype=batch.dtype,
                    device=batch.device,
                )
            if offset + batch_len > output.shape[0]:
                # Rare case for temporal VAEs whose output frame count != latent batch count
                grown_len = offset + batch_len
                extra_bytes = checked_mul(
                    grown_len, *batch.shape[1:], batch.element_size()
                )
                check_allocation(extra_bytes, batch.device, "VHS VAEDecodeBatched output resize")
                new_output = torch.empty(
                    (grown_len, *batch.shape[1:]),
                    dtype=batch.dtype,
                    device=batch.device,
                )
                new_output[:offset] = output[:offset]
                output = new_output
            output[offset : offset + batch_len] = batch
            offset += batch_len
            del batch
            pbar.update(per_batch)

        return (output[:offset],)


class VAEEncodeBatched:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "pixels": ("IMAGE",),
                "vae": ("VAE",),
                "per_batch": ("INT", {"default": 16, "min": 1}),
            }
        }

    CATEGORY = "Video Helper Suite 🎥🅥🅗🅢/batched nodes"

    RETURN_TYPES = ("LATENT",)
    FUNCTION = "encode"

    def encode(self, vae, pixels, per_batch):
        total_frames = pixels.shape[0]
        if total_frames == 0:
            return ({"samples": torch.empty((0, 4, 0, 0), dtype=torch.float32)},)

        downscale_ratio = getattr(vae, "downscale_ratio", 8)
        channels = getattr(vae, "latent_channels", 4)
        est_h = max(1, pixels.shape[1] // downscale_ratio)
        est_w = max(1, pixels.shape[2] // downscale_ratio)
        est_bytes = checked_mul(total_frames, channels, est_h, est_w, 4)
        check_allocation(est_bytes, torch.device("cpu"), "VHS VAEEncodeBatched output")

        output = None
        offset = 0
        pbar = ProgressBar(total_frames)
        for start_idx in range(0, total_frames, per_batch):
            chunk = pixels[start_idx : start_idx + per_batch]
            try:
                sub_pixels = vae.vae_encode_crop_pixels(chunk)
            except Exception:
                sub_pixels = VAEEncode.vae_encode_crop_pixels(chunk)
            encoded = vae.encode(sub_pixels[:, :, :, :3])
            batch_len = encoded.shape[0]
            if output is None:
                if total_frames == batch_len and start_idx == 0:
                    pbar.update(per_batch)
                    return ({"samples": encoded},)
                exact_bytes = checked_mul(
                    total_frames, *encoded.shape[1:], encoded.element_size()
                )
                check_allocation(exact_bytes, encoded.device, "VHS VAEEncodeBatched output")
                output = torch.empty(
                    (total_frames, *encoded.shape[1:]),
                    dtype=encoded.dtype,
                    device=encoded.device,
                )
            if offset + batch_len > output.shape[0]:
                grown_len = offset + batch_len
                extra_bytes = checked_mul(
                    grown_len, *encoded.shape[1:], encoded.element_size()
                )
                check_allocation(extra_bytes, encoded.device, "VHS VAEEncodeBatched output resize")
                new_output = torch.empty(
                    (grown_len, *encoded.shape[1:]),
                    dtype=encoded.dtype,
                    device=encoded.device,
                )
                new_output[:offset] = output[:offset]
                output = new_output
            output[offset : offset + batch_len] = encoded
            offset += batch_len
            del encoded, sub_pixels
            pbar.update(per_batch)

        return ({"samples": output[:offset]},)
