import io
import struct
import time

import torch
import torch.nn.functional as F
from PIL import Image

import latent_preview
import server
from .utils import hook

rates_table = {
    "Mochi": 24 // 6,
    "LTXV": 24 // 8,
    "HunyuanVideo": 24 // 4,
    "Cosmos1CV8x8x8": 24 // 8,
    "Wan21": 16 // 4,
    "Wan22": 24 // 4,
}


def _get_serv():
    return getattr(server.PromptServer, "instance", None)


class WrappedPreviewer(latent_preview.LatentPreviewer):
    def __init__(self, previewer, rate=8):
        self.first_preview = True
        self.last_time = 0
        self.c_index = 0
        self.rate = rate
        if hasattr(previewer, "taesd"):
            self.taesd = previewer.taesd
        elif hasattr(previewer, "latent_rgb_factors"):
            self.latent_rgb_factors = previewer.latent_rgb_factors
            self.latent_rgb_factors_bias = previewer.latent_rgb_factors_bias
            self.latent_rgb_factors_reshape = getattr(previewer, "latent_rgb_factors_reshape", None)
        else:
            raise RuntimeError("Unsupported preview type for VHS animated previews")

    def decode_latent_to_preview_image(self, preview_format, x0):
        serv = _get_serv()
        if serv is None:
            return None
        if x0.ndim == 5:
            x0 = x0.movedim(2, 1)
            x0 = x0.reshape((-1,) + x0.shape[-3:])
        num_images = x0.size(0)
        if num_images == 0:
            return None
        new_time = time.time()
        num_previews = int((new_time - self.last_time) * self.rate)
        self.last_time = self.last_time + num_previews / self.rate
        if num_previews > num_images:
            num_previews = num_images
        elif num_previews <= 0:
            return None
        if self.first_preview:
            self.first_preview = False
            serv.send_sync("VHS_latentpreview", {"length": num_images, "rate": self.rate, "id": serv.last_node_id})
            self.last_time = new_time + 1 / self.rate
        if self.c_index + num_previews > num_images:
            x0 = x0.roll(-self.c_index, 0)[:num_previews]
        else:
            x0 = x0[self.c_index : self.c_index + num_previews]
        self.process_previews(x0, self.c_index, num_images)
        self.c_index = (self.c_index + num_previews) % num_images
        return None

    @torch.no_grad()
    def process_previews(self, image_tensor, ind, leng):
        serv = _get_serv()
        if serv is None or not serv.last_node_id:
            return
        image_tensor = self.decode_latent_to_preview(image_tensor)
        if image_tensor.size(1) > 512 or image_tensor.size(2) > 512:
            image_tensor = image_tensor.movedim(-1, 1)
            if image_tensor.size(2) < image_tensor.size(3):
                height = max(1, (512 * image_tensor.size(2)) // image_tensor.size(3))
                image_tensor = F.interpolate(image_tensor, (height, 512), mode="bilinear", align_corners=False)
            else:
                width = max(1, (512 * image_tensor.size(3)) // image_tensor.size(2))
                image_tensor = F.interpolate(image_tensor, (512, width), mode="bilinear", align_corners=False)
            image_tensor = image_tensor.movedim(1, -1)
        previews_ubyte = (
            ((image_tensor + 1.0) / 2.0).clamp(0, 1).mul(0xFF)
        ).to(device="cpu", dtype=torch.uint8)
        node_id_bytes = str(serv.last_node_id).encode("ascii", errors="ignore")[:15]
        for preview in previews_ubyte:
            i = Image.fromarray(preview.numpy())
            message = io.BytesIO()
            message.write((1).to_bytes(length=4, byteorder="big") * 2)
            message.write(ind.to_bytes(length=4, byteorder="big"))
            message.write(struct.pack("16p", node_id_bytes))
            i.save(message, format="JPEG", quality=95, compress_level=1)
            serv.send_sync(server.BinaryEventTypes.PREVIEW_IMAGE, message.getvalue(), serv.client_id)
            ind = (ind + 1) % leng

    def decode_latent_to_preview(self, x0):
        if hasattr(self, "taesd"):
            return self.taesd.decode(x0).movedim(1, 3)
        if self.latent_rgb_factors_reshape is not None:
            x0 = self.latent_rgb_factors_reshape(x0)
        self.latent_rgb_factors = self.latent_rgb_factors.to(dtype=x0.dtype, device=x0.device)
        if self.latent_rgb_factors_bias is not None:
            self.latent_rgb_factors_bias = self.latent_rgb_factors_bias.to(dtype=x0.dtype, device=x0.device)
        return F.linear(x0.movedim(1, -1), self.latent_rgb_factors, bias=self.latent_rgb_factors_bias)


@hook(latent_preview, "get_previewer")
def get_latent_video_previewer(device, latent_format, *args, **kwargs):
    previewer = get_latent_video_previewer.__wrapped__(device, latent_format, *args, **kwargs)
    serv = _get_serv()
    if serv is None:
        return previewer
    try:
        extra_info = next(iter(serv.prompt_queue.currently_running.values()))[3]["extra_pnginfo"]["workflow"]["extra"]
        prev_setting = extra_info.get("VHS_latentpreview", False)
        if extra_info.get("VHS_latentpreviewrate", 0) != 0:
            rate_setting = extra_info["VHS_latentpreviewrate"]
        else:
            rate_setting = rates_table.get(latent_format.__class__.__name__, 8)
    except Exception:
        prev_setting = False
    if not prev_setting or not hasattr(previewer, "decode_latent_to_preview"):
        return previewer
    return WrappedPreviewer(previewer, rate_setting)
