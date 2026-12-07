# Handwritten LaTeX Renderer

使用 Python + Matplotlib + Pillow + SciPy 将中文解答与 LaTeX 数学公式渲染为逼真的手写作业纸效果。

![Preview](assets/demo_preview.jpg)

## 核心特性

- **中英文手写字体混合**：使用 `LongCang`（中文手写）与 `Kalam`（英文/数字手写）接管 Matplotlib `mathtext` 渲染。
- **自然手写扰动**：逐行随机微抖动、轻微旋转、低频二维弹性形变与墨水压力浓淡变化，打破印刷字体的重复感。
- **真实纸张与光影**：多尺度纸浆纤维纹理、横线作业纸底纹、右上角暖色台灯衰减、左侧书脊阴影、正片叠底墨水与轻微相机成像噪点。
- **自动排版适配**：支持标题、正文、缩进、独立公式、手绘风格表格与直方图/分布函数图，自动缩放防越界。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 下载开源手写字体到 fonts/ 目录
python scripts/download_fonts.py

# 3. 运行示例生成手写效果图
python scripts/demo.py
```

生成的图片位于 `output/demo.jpg`。

## 注意事项

- Matplotlib 原生 `mathtext` 不支持在 `$...$` 内直接写中文，请将中文放在 `$...$` 外部。
- `hw_renderer.py` 会自动将 `\le` / `\ge` 规范化为 `\leq` / `\geq`。
