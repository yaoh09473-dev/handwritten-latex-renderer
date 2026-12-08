"""示例脚本：在 5mm 纹理方格纸上渲染一道概率论手写解答。"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.hw_renderer import render_handwritten_grid_page, setup_fonts

DEMO_LINES = [
    (36,  0.0,   "总习题七  1.", 18.2),
    (38,  1.0,   r"解：设 $X_1, X_2, \cdots, X_n$ 为来自总体 $X$ 的样本，", 14.8),
    (76,  2.0,   r"$x_1, x_2, \cdots, x_n$ 为样本观察值。", 14.8),

    (36,  3.1,   r"(1) 求 $p$ 的矩估计：", 15.5),
    (60,  4.05,  r"由题意，总体 $X$ 服从几何分布，分布律为：", 14.5),
    (108, 5.1,   r"$P\{X=x\} = (1-p)^{x-1}p,\quad x=1, 2, \cdots\ (0 < p < 1)$", 15.2),
    (60,  6.15,  r"总体一阶矩（数学期望）为：", 14.5),
    (120, 7.6,   r"$E(X) = \sum_{x=1}^{\infty} x(1-p)^{x-1}p = \frac{1}{p}$", 16.8),
    (60,  9.05,  r"令样本一阶矩等于总体一阶矩，即 $\bar{X} = E(X)$，得：", 14.5),
    (132, 10.35, r"$\frac{1}{p} = \bar{X}$", 16.8),
    (60,  11.5,  r"解得 $p$ 的矩估计量为：", 14.5),
    (132, 12.9,  r"$\hat{p} = \frac{1}{\bar{X}} = \frac{n}{\sum_{i=1}^{n} X_i}$", 17.2),

    (36,  15.15, r"(2) 求 $p$ 的最大似然估计：", 15.5),
    (60,  16.1,  r"似然函数为：", 14.5),
    (78,  17.55, r"$L(p) = \prod_{i=1}^{n} P\{X=x_i\} = \prod_{i=1}^{n} (1-p)^{x_i-1} p = p^n (1-p)^{\sum_{i=1}^{n} x_i - n}$", 14.3),
    (60,  18.95, r"两边取自然对数，得对数似然函数：", 14.5),
    (96,  20.35, r"$\ln L(p) = n \ln p + \left(\sum_{i=1}^{n} x_i - n\right) \ln(1-p)$", 15.8),
    (60,  21.75, r"对 $p$ 求导并令导数为 $0$：", 14.5),
    (100, 23.55, r"$\frac{d \ln L(p)}{dp} = \frac{n}{p} - \frac{\sum_{i=1}^{n} x_i - n}{1-p} = 0$", 16.0),
    (60,  25.1,  r"整理得 $n(1-p) = p\left(\sum_{i=1}^{n} x_i - n\right)$，即 $n = p \sum_{i=1}^{n} x_i$，", 14.4),
    (60,  26.5,  r"解得 $p = \frac{n}{\sum_{i=1}^{n} x_i} = \frac{1}{\bar{x}}$。故 $p$ 的最大似然估计量为 $\hat{p} = \frac{1}{\bar{X}} = \frac{n}{\sum_{i=1}^{n} X_i}$。", 14.4),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="渲染手写数学作业示例")
    parser.add_argument("--font-dir", default=os.path.join(ROOT, "fonts"), help="字体目录")
    parser.add_argument("--font-zh", default="ZhiMangXing-Regular.ttf", help="中文字体文件名")
    parser.add_argument("--font-en", default="Caveat.ttf", help="英文/LaTeX 字体文件名")
    parser.add_argument("--out", default=os.path.join(ROOT, "assets", "demo_preview.jpg"), help="输出图片路径")
    parser.add_argument("--texture", type=float, default=1.15, help="纸张纹理强度")
    parser.add_argument("--seed", type=int, default=202612, help="随机种子")
    args = parser.parse_args()

    setup_fonts(
        font_zh=os.path.join(args.font_dir, args.font_zh),
        font_en=os.path.join(args.font_dir, args.font_en),
    )
    out = render_handwritten_grid_page(
        DEMO_LINES,
        output_path=args.out,
        paper_texture_strength=args.texture,
        seed=args.seed,
    )
    print(f"Saved: {out} ({os.path.getsize(out) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
