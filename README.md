# TGA to PNG · TGA 贴图转 PNG

适用于 ByteArtist 和 ComfyUI。节点读取工作台输入目录中的 TGA，按原始像素尺寸生成 PNG，并在画布预览。RGB 贴图输出 RGB PNG，含透明通道的贴图保留透明度。常见未压缩或 RLE 压缩的 TGA 由 Pillow 解码。

## 在 BA 使用

1. 在 BA Manager 的「通过 URL 链接下载 → 插件下载」安装本仓库，重启工作台。搜索 **TGA 贴图转 PNG**。
2. 在节点选择或上传 TGA。如果 BA 图片选择器过滤了 TGA，可在当前工作台源地址后打开 `/api/tga-png/upload` 上传原文件，刷新画布文件列表后选择。原生 ComfyUI 使用 `/tga-png/upload`。
3. 在 BA 的 `workbench_url` 填当前工作台源地址后运行节点。`png_url` 是工作台的 PNG 下载链接，也可从节点预览保存。原生同源使用时可留空。
4. `image` 可接后续图像节点；`mask` 符合 ComfyUI 约定，透明处为 1，不透明处为 0。`upload_url` 可用于上传下一张贴图。

PNG 在工作台输出目录的 `tga-png` 子目录中按内容区分，同名不同内容可共存。依赖使用 ComfyUI 环境已有的 Pillow、NumPy、PyTorch 和 aiohttp。
