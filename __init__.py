"""Convert an uploaded TGA texture into a downloadable PNG."""
import hashlib
import os
import tempfile
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import folder_paths
import numpy as np
import torch
from aiohttp import web
from comfy_execution.graph import ExecutionBlocker
from PIL import Image
from server import PromptServer


@PromptServer.instance.routes.get("/tga-png/upload")
async def upload_page(request):
    return web.FileResponse(Path(__file__).with_name("upload.html"),
                            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


def input_path(name):
    root = Path(folder_paths.get_input_directory()).resolve()
    path = (root / name).resolve()
    if root not in path.parents or path.suffix.lower() != ".tga" or not path.is_file():
        raise ValueError("请选择当前工作台 input 目录中的 .tga 文件")
    return path


def api_prefix(workbench_url):
    base = workbench_url.strip().rstrip("/")
    if not base:
        return ""
    parts = urlsplit(base)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None
            or parts.path or parts.query or parts.fragment):
        raise ValueError("请输入当前工作台的源地址，例如 https://your-workbench.example")
    return base + "/api"


class TgaToPng:
    CATEGORY = "image/convert"
    FUNCTION = "convert"
    OUTPUT_NODE = True
    RETURN_TYPES = ("IMAGE", "MASK", "STRING", "STRING")
    RETURN_NAMES = ("image", "mask", "png_url", "upload_url")

    @classmethod
    def INPUT_TYPES(cls):
        root = Path(folder_paths.get_input_directory())
        files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                       if p.suffix.lower() == ".tga" and p.is_file())
        return {"required": {"image": (["", *files], {"image_upload": True})},
                "optional": {"workbench_url": ("STRING", {"default": ""})}}

    @classmethod
    def IS_CHANGED(cls, image, workbench_url=""):
        if not image:
            return ""
        digest = hashlib.sha256()
        with input_path(image).open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def convert(self, image, workbench_url=""):
        prefix = api_prefix(workbench_url)
        upload = prefix + "/tga-png/upload"
        if not image:
            return {"ui": {"text": [upload]}, "result": (ExecutionBlocker(None), ExecutionBlocker(None), "", upload)}

        source = input_path(image)
        output = Path(folder_paths.get_output_directory()).resolve()
        prefix_dir = output / "tga-png"
        prefix_dir.mkdir(parents=True, exist_ok=True)
        if prefix_dir.resolve().parent != output:
            raise ValueError("Invalid PNG output directory")

        with Image.open(source, formats=["TGA"]) as texture:
            if texture.mode == "P":
                has_alpha = texture.palette is not None and texture.palette.mode == "RGBA"
                texture = texture.convert("RGBA" if has_alpha else "RGB")
            texture.load()
            with tempfile.TemporaryDirectory(dir=prefix_dir) as stage:
                candidate = Path(stage) / "image.png"
                texture.save(candidate, format="PNG")
                digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
                directory = prefix_dir / digest
                directory.mkdir(exist_ok=True)
                if directory.resolve().parent != prefix_dir:
                    raise ValueError("Invalid texture output directory")
                target = directory / source.with_suffix(".png").name
                os.replace(candidate, target)
            rgb = np.asarray(texture.convert("RGB"), dtype=np.float32) / 255.0
            if "A" in texture.getbands():
                mask = 1.0 - np.asarray(texture.getchannel("A"), dtype=np.float32) / 255.0
            else:
                mask = np.zeros(rgb.shape[:2], dtype=np.float32)

        descriptor = {"filename": target.name, "subfolder": directory.relative_to(output).as_posix(), "type": "output"}
        link = prefix + "/view?" + urlencode(descriptor)
        return {"ui": {"images": [descriptor], "text": [link]},
                "result": (torch.from_numpy(rgb).unsqueeze(0), torch.from_numpy(mask).unsqueeze(0), link, upload)}


NODE_CLASS_MAPPINGS = {"TgaTextureToPng": TgaToPng}
NODE_DISPLAY_NAME_MAPPINGS = {"TgaTextureToPng": "TGA to PNG / TGA 贴图转 PNG"}
