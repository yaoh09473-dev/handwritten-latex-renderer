"""
hw_renderer.py — 逼真手写中文 + LaTeX 数学公式方格纸渲染引擎 (V4 精简版)

特性：
- 仅露出窄幅纸张边界与贴边投影（无木桌背景），纯代码生成 5mm 淡灰蓝方格线与 80g 纸张多尺度肌理；
- 中文逐字独立抖动 + LaTeX 公式手写体渲染（默认钟齐志莽行书 + Caveat）；
- 物理正片叠底墨迹合成，自然吸收纸面光影、纤维颗粒与方格底纹。
"""

import os
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
from scipy.ndimage import affine_transform, gaussian_filter, map_coordinates

_RE_MATH = re.compile(r"(\$[^$]+\$)")
_RE_LE = re.compile(r"\\le(?![a-zA-Z])")
_RE_GE = re.compile(r"\\ge(?![a-zA-Z])")


def setup_fonts(font_zh: str, font_en: str, font_zh_fallback: str | None = None) -> None:
    """注册中文字体与 LaTeX 数学手写字体。"""
    font_manager.fontManager.addfont(font_zh)
    families = [font_manager.FontProperties(fname=font_zh).get_name()]

    if font_zh_fallback and os.path.exists(font_zh_fallback):
        font_manager.fontManager.addfont(font_zh_fallback)
        families.append(font_manager.FontProperties(fname=font_zh_fallback).get_name())

    font_manager.fontManager.addfont(font_en)
    en_name = font_manager.FontProperties(fname=font_en).get_name()
    families.append(en_name)

    plt.rcParams.update({
        "font.family": families,
        "mathtext.fontset": "custom",
        "mathtext.rm": en_name,
        "mathtext.it": en_name,
        "mathtext.bf": en_name,
        "mathtext.cal": en_name,
        "axes.unicode_minus": False,
    })


def _smooth_field(
    rng: np.random.Generator,
    w: int,
    h: int,
    downscale: int,
    sigma: float,
    mean: float = 0.0,
    std: float = 1.0,
) -> np.ndarray:
    """在低分辨率网格生成平滑高斯随机场并双线性上采样至 (h, w)。"""
    field = gaussian_filter(
        rng.normal(mean, std, (h // downscale, w // downscale)).astype(np.float32),
        sigma=sigma,
    )
    return np.asarray(Image.fromarray(field).resize((w, h), Image.BILINEAR), dtype=np.float32)


def _rotate_layer(arr: np.ndarray, tilt_deg: float) -> np.ndarray:
    """绕图像中心旋转二维图层。"""
    if abs(tilt_deg) <= 1e-3:
        return arr
    h, w = arr.shape
    rad = np.deg2rad(tilt_deg)
    c_a, s_a = np.cos(rad), np.sin(rad)
    rot_m = np.array([[c_a, s_a], [-s_a, c_a]], dtype=np.float32)
    center = np.array([h * 0.5, w * 0.5], dtype=np.float32)
    return affine_transform(arr, rot_m, offset=center - rot_m @ center, order=1, mode="constant", cval=0.0)


def _make_paper_mask(w: int, h: int, margin_x: int, margin_y: int, tilt_deg: float) -> np.ndarray:
    """生成带轻微手持拍摄倾角的白纸掩码 (0..1 float32)。"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * 0.5
    rad = np.deg2rad(tilt_deg)
    cos_a, sin_a = np.cos(rad), np.sin(rad)
    xr = (xx - cx) * cos_a - (yy - cy) * sin_a + cx
    yr = (xx - cx) * sin_a + (yy - cy) * cos_a + cy
    mask = ((xr >= margin_x) & (xr <= w - margin_x) & (yr >= margin_y) & (yr <= h - margin_y)).astype(np.float32)
    return gaussian_filter(mask, sigma=0.9)


def build_grid_paper_canvas(
    w: int = 1600,
    h: int = 2360,
    margin_x: int = 44,
    margin_y: int = 46,
    grid_step: int = 36,
    grid_inset_x: int = 64,
    grid_inset_y: int = 72,
    grid_color: tuple[float, float, float] = (0.64, 0.69, 0.73),
    grid_alpha: float = 0.42,
    texture_strength: float = 1.15,
    tilt_deg: float = -0.55,
    seed: int = 202612,
) -> tuple[np.ndarray, np.ndarray, tuple[int, int]]:
    """纯代码生成「窄边纸张边界 + 80g 纹理纸 + 5mm 方格线」画布。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    gx, gy = xx / w, yy / h
    lamp_grad = 0.62 * gx + 0.38 * (1.0 - gy)

    # 1) 素色浅灰底衬 + 纸缘环境投影
    bg_lum = 0.77 + 0.045 * lamp_grad + gaussian_filter(rng.normal(0, 1, (h, w)).astype(np.float32), 1.1) * 0.008
    backdrop = np.clip(np.stack([bg_lum + 0.006, bg_lum + 0.002, bg_lum - 0.008], axis=-1), 0.0, 1.0)

    paper_mask = _make_paper_mask(w, h, margin_x, margin_y, tilt_deg)
    shadow_soft = gaussian_filter(np.roll(np.roll(paper_mask, 12, axis=0), -10, axis=1), sigma=18.0)
    shadow_tight = gaussian_filter(np.roll(np.roll(paper_mask, 4, axis=0), -3, axis=1), sigma=3.5)
    canvas = backdrop * (1.0 - 0.24 * shadow_soft - 0.22 * shadow_tight)[:, :, None]

    # 2) 纸张光照基底 + 多尺度物理肌理（颗粒、毡纹、纤维、顺光微起伏软折痕）
    paper = np.stack([
        0.922 + 0.052 * lamp_grad,
        0.916 + 0.048 * lamp_grad,
        0.902 + 0.040 * lamp_grad,
    ], axis=-1)

    tooth = (
        0.015 * gaussian_filter(rng.normal(0, 1, (h, w)).astype(np.float32), 0.7)
        + 0.012 * gaussian_filter(rng.normal(0, 1, (h, w)).astype(np.float32), 1.9)
        + 0.0055 * (
            gaussian_filter(rng.normal(0, 1, (h, w)).astype(np.float32), (0.9, 5.5))
            + gaussian_filter(rng.normal(0, 1, (h, w)).astype(np.float32), (5.5, 0.9))
        )
    )
    pulp = _smooth_field(rng, w, h, downscale=2, sigma=3.5)
    fibers = (
        gaussian_filter((rng.uniform(0, 1, (h, w)).astype(np.float32) > 0.9965).astype(np.float32), (0.7, 2.6))
        + gaussian_filter((rng.uniform(0, 1, (h, w)).astype(np.float32) > 0.9965).astype(np.float32), (2.6, 0.7))
    )
    undulation = _smooth_field(rng, w, h, downscale=8, sigma=5.5)
    soft_crease = np.exp(-(((gy - (0.52 + 0.025 * gx + 0.01 * np.sin(gx * 5.0))) / 0.018) ** 2)) * 0.32
    gy_h, gx_h = np.gradient(undulation * 1.45 + soft_crease)
    relief = np.clip((0.72 * gx_h - 0.69 * gy_h) * 2.8, -0.028, 0.028)

    delta_lum = (tooth + 0.010 * pulp + relief - 0.045 * fibers) * texture_strength
    paper[:, :, 0] += delta_lum * 1.03
    paper[:, :, 1] += delta_lum * 1.00
    paper[:, :, 2] += delta_lum * 0.94 - 0.008 * fibers * texture_strength
    paper = np.clip(paper, 0.0, 1.0)

    # 3) 印刷 5mm 方格线（同步微倾角旋转，正片叠底融入纸纹）
    gx0, gy0 = margin_x + grid_inset_x, margin_y + grid_inset_y
    n_cols = (w - 2 * gx0) // grid_step
    n_rows = (h - 2 * gy0) // grid_step
    gx1, gy1 = gx0 + n_cols * grid_step, gy0 + n_rows * grid_step

    grid = np.zeros((h, w), dtype=np.float32)
    for c in range(n_cols + 1):
        x = gx0 + c * grid_step
        grid[gy0:gy1 + 1, max(0, x - 1):min(w, x + 1)] = np.maximum(
            grid[gy0:gy1 + 1, max(0, x - 1):min(w, x + 1)], 1.25 if c in (0, n_cols) else 1.0
        )
    for r in range(n_rows + 1):
        y = gy0 + r * grid_step
        grid[max(0, y - 1):min(h, y + 1), gx0:gx1 + 1] = np.maximum(
            grid[max(0, y - 1):min(h, y + 1), gx0:gx1 + 1], 1.25 if r in (0, n_rows) else 1.0
        )

    grid = _rotate_layer(gaussian_filter(grid, sigma=0.55), tilt_deg)
    g_a = np.clip(grid * grid_alpha, 0.0, 0.65)[:, :, None]
    g_col = np.array(grid_color, dtype=np.float32)[None, None, :]
    paper = paper * (1.0 - g_a) + (paper * g_col) * g_a

    out = canvas * (1.0 - paper_mask[:, :, None]) + paper * paper_mask[:, :, None]
    out = np.clip(out + rng.normal(0, 0.004, (h, w, 3)).astype(np.float32), 0.0, 1.0)
    return out, paper_mask, (gx0, gy0)


def _tokenize_mixed(text: str) -> list[tuple[str, str]]:
    tokens = []
    for part in _RE_MATH.split(text):
        if not part:
            continue
        if part.startswith("$") and part.endswith("$"):
            tokens.append(("math", part))
        else:
            tokens.extend(("char", ch) for ch in part)
    return tokens


def render_handwritten_grid_page(
    lines: list[tuple[float, float, str, float]],
    output_path: str,
    width: int = 1600,
    height: int = 2360,
    grid_step: int = 36,
    line_spacing: float = 72.0,
    top_grid_rows: float = 1.6,
    ink_rgb: tuple[int, int, int] = (26, 31, 42),
    paper_texture_strength: float = 1.15,
    tilt_deg: float = -0.55,
    seed: int = 202612,
) -> str:
    """将手写行列表渲染并物理正片叠底合成到方格纹理纸画布上。"""
    rng = np.random.default_rng(seed)
    bg_arr, paper_mask, (gx0, gy0) = build_grid_paper_canvas(
        w=width,
        h=height,
        grid_step=grid_step,
        texture_strength=paper_texture_strength,
        tilt_deg=tilt_deg,
        seed=seed,
    )

    dpi = 220
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor="none")
    ax = fig.add_axes([0, 0, 1, 1], facecolor="none")
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    renderer = fig.canvas.get_renderer()
    ink_hex = "#{:02x}{:02x}{:02x}".format(*ink_rgb)

    for x_off, row_idx, raw_text, base_size in lines:
        text = _RE_GE.sub(r"\\geq", _RE_LE.sub(r"\\leq", raw_text))
        x_start = gx0 + x_off
        y_base = gy0 + top_grid_rows * grid_step + row_idx * line_spacing
        line_slope = float(rng.uniform(-0.005, 0.0045))
        cur_x = x_start + float(rng.uniform(-5.0, 7.0))
        y_walk = 0.0

        for kind, tok in _tokenize_mixed(text):
            if tok == " ":
                cur_x += base_size * 0.55
                continue
            y_walk = 0.65 * y_walk + float(rng.uniform(-1.9, 1.9))
            y_pos = y_base + (cur_x - x_start) * line_slope + y_walk

            if kind == "char":
                sz = base_size * float(rng.uniform(0.92, 1.09))
                rot = float(rng.uniform(-4.0, 4.0))
                tx, ty = cur_x, y_pos
            else:
                sz = base_size * float(rng.uniform(1.03, 1.11))
                rot = float(rng.uniform(-1.3, 1.3))
                tx, ty = cur_x + 3.0, y_pos + float(rng.uniform(-1.5, 1.5))

            t = ax.text(tx, ty, tok, fontsize=sz, color=ink_hex, va="baseline", ha="left", rotation=rot, rotation_mode="anchor")
            bb = t.get_window_extent(renderer=renderer)
            if kind == "char":
                cur_x += max(bb.width, sz * 1.12) + float(rng.uniform(-1.8, 2.8))
            else:
                cur_x += bb.width + float(rng.uniform(3.5, 7.0))

    fig.canvas.draw()
    ink_alpha = np.asarray(fig.canvas.buffer_rgba(), dtype=np.uint8)[:, :, 3].astype(np.float32)
    plt.close(fig)

    # 双尺度有机笔画形变 + 与纸张同步微倾角旋转
    dx = _smooth_field(rng, width, height, 4, 5.0) * 10.0 + gaussian_filter(rng.normal(0, 1, (height, width)).astype(np.float32), 1.4) * 1.5
    dy = _smooth_field(rng, width, height, 4, 5.0) * 10.0 + gaussian_filter(rng.normal(0, 1, (height, width)).astype(np.float32), 1.4) * 1.5
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    alpha = map_coordinates(ink_alpha, [np.clip(yy + dy, 0, height - 1), np.clip(xx + dx, 0, width - 1)], order=1, mode="nearest") / 255.0
    alpha = _rotate_layer(alpha, tilt_deg) * paper_mask

    # 中性笔毛细渗透 + 书写力度起伏 + 吃进纸张颗粒纹理
    alpha = np.clip(0.70 * alpha + 0.30 * gaussian_filter(alpha, sigma=0.62), 0.0, 1.0)
    pressure = np.clip(_smooth_field(rng, width, height, 4, 4.5, mean=0.90, std=0.09), 0.74, 1.0)
    lum = 0.299 * bg_arr[:, :, 0] + 0.587 * bg_arr[:, :, 1] + 0.114 * bg_arr[:, :, 2]
    tooth_bite = 1.0 - np.clip((lum - gaussian_filter(lum, sigma=2.2)) * 5.0, -0.07, 0.18)
    alpha = np.clip(alpha * pressure * tooth_bite, 0.0, 1.0)[:, :, None]

    # 物理正片叠底合成
    ink_albedo = np.array([c / 255.0 for c in ink_rgb], dtype=np.float32)
    comp = bg_arr * (1.0 - alpha) + (bg_arr * ink_albedo * 1.12) * alpha
    comp = np.clip(comp + rng.normal(0, 0.0038, (height, width, 3)).astype(np.float32) * alpha, 0.0, 1.0)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    Image.fromarray((comp * 255.0).astype(np.uint8), mode="RGB").save(output_path, format="JPEG", quality=92, subsampling=0)
    return output_path
