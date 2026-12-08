# Handwritten LaTeX Renderer (V4)

纯 Python（Matplotlib + NumPy + SciPy + Pillow）实现的手写中文与 LaTeX 数学公式渲染工具：自动生成带窄边纸缘投影、80g 多尺度纸张肌理与 5mm 淡灰蓝方格线的实拍风格作业图。

![Preview](assets/demo_preview.jpg)

## 核心特性

- **纯代码纸张与方格线**：仅露出窄幅纸张边界与贴边投影（无木桌背景），支持调节方格间距、线色与纸纹粗糙度。
- **逐字有机手写排版**：中文逐字独立随机字号、倾角与基线微漂移，LaTeX 公式自动规范 `\le`/`\ge` 并使用手写英文字体渲染。
- **物理正片叠底墨迹**：双尺度微小笔画形变 + 中性笔毛细渗透 + 书写力度浓淡 + 吃进纸张纹理颗粒。

## 快速开始

```bash
pip install -r requirements.txt

# 1. 下载默认开源字体（钟齐志莽行书 + Caveat；加 --extra 可同时下载悠哉手写体 + Handlee）
python scripts/download_fonts.py

# 2. 运行示例渲染
python scripts/demo.py
```

### 切换字体或调整参数

```bash
python scripts/demo.py --font-zh Yozai-Regular.ttf --font-en Handlee-Regular.ttf --texture 1.25 --out output.jpg
```

## 项目结构

```text
handwritten-latex-renderer/
├── src/hw_renderer.py         # 核心渲染引擎（纸张、方格、逐字排版、物理墨迹合成）
├── scripts/download_fonts.py  # 开源字体一键下载脚本
├── scripts/demo.py            # 命令行示例脚本
├── assets/demo_preview.jpg    # 示例输出效果图
├── fonts/                     # 字体存放目录（由下载脚本填充）
├── requirements.txt
└── LICENSE
```
