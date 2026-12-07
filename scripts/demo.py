"""Generate a sample handwritten-style math homework page."""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

import hw_renderer

SAMPLE_ITEMS = [
    ("title", "总习题七  1."),
    ("text", r"解：设 $X_1, X_2, \cdots, X_n$ 为来自总体 $X$ 的样本，$x_1, \cdots, x_n$ 为样本观察值。"),
    ("text", r"(1) 求 $p$ 的矩估计："),
    ("indent", r"总体 $X$ 服从几何分布，$P\{X=x\}=(1-p)^{x-1}p,\ x=1,2,\cdots\ (0<p<1)$。"),
    ("math", r"$E(X) = \sum_{x=1}^{\infty} x(1-p)^{x-1}p = \frac{1}{p}$"),
    ("indent", r"令 $\bar{X} = E(X)$，解得 $p$ 的矩估计量为："),
    ("math", r"$\hat{p} = \frac{1}{\bar{X}} = \frac{n}{\sum_{i=1}^{n} X_i}$"),
    ("text", r"(2) 求 $p$ 的最大似然估计："),
    ("math", r"$L(p) = \prod_{i=1}^{n} (1-p)^{x_i-1}p = p^n (1-p)^{\sum_{i=1}^{n} x_i - n}$"),
    ("math", r"$\frac{d\ln L(p)}{dp} = \frac{n}{p} - \frac{\sum_{i=1}^{n} x_i - n}{1-p} = 0 \Rightarrow \hat{p} = \frac{1}{\bar{X}}$"),
]

if __name__ == "__main__":
    os.makedirs(os.path.join(REPO_ROOT, "output"), exist_ok=True)
    out = os.path.join(REPO_ROOT, "output", "demo.jpg")
    hw_renderer.render_problem_image(SAMPLE_ITEMS, out, seed_str="demo_01")
    print(f"Generated: {out}")
