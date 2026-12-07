import re
import os
import hashlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image, ImageFilter
from scipy.ndimage import map_coordinates, gaussian_filter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_ZH = os.environ.get("HW_FONT_ZH", os.path.join(REPO_ROOT, "fonts", "LongCang-Regular.ttf"))
FONT_EN = os.environ.get("HW_FONT_EN", os.path.join(REPO_ROOT, "fonts", "Kalam-Regular.ttf"))

font_manager.fontManager.addfont(FONT_ZH)
font_manager.fontManager.addfont(FONT_EN)
ZH_NAME = font_manager.FontProperties(fname=FONT_ZH).get_name()
EN_NAME = font_manager.FontProperties(fname=FONT_EN).get_name()

plt.rcParams["font.family"] = [ZH_NAME, EN_NAME]
plt.rcParams["mathtext.fontset"] = "custom"
plt.rcParams["mathtext.rm"] = EN_NAME
plt.rcParams["mathtext.it"] = EN_NAME
plt.rcParams["mathtext.bf"] = EN_NAME
plt.rcParams["axes.unicode_minus"] = False

W = 1240
DPI = 150
TOP_MARGIN = 135
LINE_SPACING = 66

_PAPER_CACHE = {}


def _get_paper_albedo(w, h, variant):
    key = (w, h, variant)
    if key in _PAPER_CACHE:
        return _PAPER_CACHE[key]

    rng = np.random.default_rng(1000 + variant * 37)
    albedo = np.ones((h, w, 3), dtype=np.float32)
    albedo[:, :, 0] = 0.965
    albedo[:, :, 1] = 0.952
    albedo[:, :, 2] = 0.922

    # Multi-scale paper pulp texture
    coarse = gaussian_filter(rng.normal(0, 1.0, (max(8, h // 8), max(8, w // 8))).astype(np.float32), sigma=8)
    coarse = np.array(Image.fromarray(coarse).resize((w, h), Image.BILINEAR))
    coarse = coarse / (np.std(coarse) + 1e-6) * 0.012

    medium = gaussian_filter(rng.normal(0, 1.0, (max(16, h // 2), max(16, w // 2))).astype(np.float32), sigma=3.0)
    medium = np.array(Image.fromarray(medium).resize((w, h), Image.BILINEAR))
    medium = medium / (np.std(medium) + 1e-6) * 0.009

    fine = rng.normal(0, 0.010, (h, w)).astype(np.float32)
    fine_h = gaussian_filter(fine, sigma=(0.5, 1.8)) * 0.8
    fine_v = gaussian_filter(fine, sigma=(1.8, 0.5)) * 0.4
    tex = coarse + medium + fine_h + fine_v

    albedo += tex[:, :, None]
    albedo[:, :, 0] += fine_h * 0.25
    albedo[:, :, 2] -= fine_h * 0.20

    # Soft horizontal ruled lines
    line_rgb = np.array([0.70, 0.77, 0.85], dtype=np.float32)
    for y in range(TOP_MARGIN, h - 75, LINE_SPACING):
        alpha = 0.48
        albedo[y:y+2, 65:w-65, :] = (1 - alpha) * albedo[y:y+2, 65:w-65, :] + alpha * line_rgb

    # Subtle red left margin line
    margin_x = 112
    red_rgb = np.array([0.86, 0.65, 0.65], dtype=np.float32)
    albedo[85:h-60, margin_x:margin_x+2, :] = (
        0.60 * albedo[85:h-60, margin_x:margin_x+2, :] + 0.40 * red_rgb
    )

    albedo = np.clip(albedo, 0.0, 1.0)
    if len(_PAPER_CACHE) > 24:
        _PAPER_CACHE.clear()
    _PAPER_CACHE[key] = albedo
    return albedo


def _compute_lighting_field(w, h, variant):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w
    v = yy / h

    # Slight lamp position variety across sheets
    lamp_positions = [
        (0.82, 0.14),
        (0.76, 0.18),
        (0.24, 0.14),
        (0.85, 0.22),
        (0.68, 0.12),
        (0.32, 0.16),
    ]
    lu, lv = lamp_positions[variant % len(lamp_positions)]
    dist2 = ((u - lu) * 1.1) ** 2 + ((v - lv) * 1.25) ** 2
    lamp = 1.04 - 0.23 * (1.0 - np.exp(-dist2 * 1.35))

    phase = (variant % 6) * 0.7
    wave = (
        0.020 * np.sin(u * 3.6 + v * 1.3 + phase)
        + 0.013 * np.cos(v * 5.0 - u * 1.1 + phase * 0.5)
    )
    spine_shadow = 1.0 - 0.15 * np.exp(-((u / 0.075) ** 1.7))

    su = 0.12 if lu > 0.5 else 0.88
    shadow_d2 = ((u - su) / 0.45) ** 2 + ((v - 0.96) / 0.35) ** 2
    soft_shadow = 1.0 - 0.10 * np.exp(-shadow_d2 * 1.6)

    illum = lamp * spine_shadow * soft_shadow + wave
    rad2 = (u - 0.5) ** 2 + (v - 0.5) ** 2
    lens_vig = 1.0 - 0.15 * rad2

    r_gain = illum * (1.016 - 0.022 * (1.0 - lamp)) * lens_vig
    g_gain = illum * 1.000 * lens_vig
    b_gain = illum * (0.974 + 0.028 * (1.0 - lamp)) * lens_vig
    return np.stack([r_gain, g_gain, b_gain], axis=-1)


def _draw_embedded_plot(ax, plot_id, y_top, ink):
    """Draw a hand-drawn style mini-plot directly in pixel coordinates."""
    if plot_id == "hist_6_2_2":
        # Histogram for 习题 6.2 2: [183.5,192.5)..[219.5,228.5), freqs=[3,4,6,6,1], width=9, density=f/(20*9)
        x0, y0, pw, ph = 250, y_top + 260, 740, 220
        # Axes
        ax.plot([x0, x0 + pw], [y0, y0], color=ink, lw=1.8)
        ax.plot([x0, x0], [y0, y0 - ph - 20], color=ink, lw=1.8)
        ax.text(x0 + pw + 10, y0 + 6, "质量(g)", fontsize=13, color=ink)
        ax.text(x0 - 45, y0 - ph - 28, "频率/组距", fontsize=13, color=ink)
        edges = ["183.5", "192.5", "201.5", "210.5", "219.5", "228.5"]
        dens = [3/180, 2/180, 8/180, 6/180, 1/180]
        max_d = 0.05
        bar_w = (pw - 80) / 5.0
        start_x = x0 + 35
        for i, d in enumerate(dens):
            bx = start_x + i * bar_w
            bh = (d / max_d) * ph
            ax.plot([bx, bx, bx + bar_w, bx + bar_w], [y0, y0 - bh, y0 - bh, y0], color=ink, lw=1.8)
            ax.text(bx + bar_w * 0.5, y0 - bh - 10, f"{d:.4f}", fontsize=11.5, color=ink, ha="center")
        for i, lb in enumerate(edges):
            ex = start_x + i * bar_w
            ax.plot([ex, ex], [y0, y0 + 6], color=ink, lw=1.3)
            ax.text(ex, y0 + 26, lb, fontsize=11.5, color=ink, ha="center")
        return 320

    elif plot_id == "cdf_2_3_3":
        # CDF of (0-1) distribution
        x0, y0, pw, ph = 280, y_top + 220, 620, 175
        ax.plot([x0 - 60, x0 + pw], [y0, y0], color=ink, lw=1.8)
        ax.plot([x0 + 140, x0 + 140], [y0 + 20, y0 - ph - 25], color=ink, lw=1.8)
        ox = x0 + 140
        ax.text(x0 + pw + 10, y0 + 6, r"$x$", fontsize=14, color=ink)
        ax.text(ox + 10, y0 - ph - 25, r"$F(x)$", fontsize=14, color=ink)
        y1 = y0 - ph * 0.88
        yp = y0 - ph * 0.50
        x1 = ox + 190
        # Segments
        ax.plot([x0 - 50, ox], [y0, y0], color=ink, lw=2.3)
        ax.plot([ox, x1], [yp, yp], color=ink, lw=2.3)
        ax.plot([x1, x0 + pw - 20], [y1, y1], color=ink, lw=2.3)
        # Dashed guides
        ax.plot([x1, x1], [y0, y1], color=ink, lw=1.0, ls="--", alpha=0.6)
        ax.plot([ox, x1], [y1, y1], color=ink, lw=1.0, ls="--", alpha=0.6)
        # Labels
        ax.text(ox - 16, y0 + 22, "0", fontsize=13, color=ink)
        ax.text(x1 - 6, y0 + 22, "1", fontsize=13, color=ink)
        ax.text(ox - 58, yp + 5, r"$1-p$", fontsize=13, color=ink)
        ax.text(ox - 24, y1 + 5, "1", fontsize=13, color=ink)
        return 270

    elif plot_id == "cdf_2_3_4":
        # CDF of X in {-2,-1,0,1} with probs 1/5, 1/6, 1/3, 3/10 -> cum: 0, 1/5(0.2), 11/30(0.367), 7/10(0.7), 1
        x0, y0, pw, ph = 240, y_top + 240, 720, 195
        ox = x0 + 380
        ax.plot([x0, x0 + pw], [y0, y0], color=ink, lw=1.8)
        ax.plot([ox, ox], [y0 + 20, y0 - ph - 25], color=ink, lw=1.8)
        ax.text(x0 + pw + 10, y0 + 6, r"$x$", fontsize=14, color=ink)
        ax.text(ox + 10, y0 - ph - 25, r"$F(x)$", fontsize=14, color=ink)
        dx = 125
        xs = [ox - 2*dx, ox - dx, ox, ox + dx]
        ys = [y0 - ph*0.20, y0 - ph*0.367, y0 - ph*0.70, y0 - ph*1.00]
        # Steps
        ax.plot([x0 + 15, xs[0]], [y0, y0], color=ink, lw=2.2)
        ax.plot([xs[0], xs[1]], [ys[0], ys[0]], color=ink, lw=2.2)
        ax.plot([xs[1], xs[2]], [ys[1], ys[1]], color=ink, lw=2.2)
        ax.plot([xs[2], xs[3]], [ys[2], ys[2]], color=ink, lw=2.2)
        ax.plot([xs[3], x0 + pw - 20], [ys[3], ys[3]], color=ink, lw=2.2)
        for xv, lb in zip(xs, ["-2", "-1", "0", "1"]):
            ax.plot([xv, xv], [y0, y0 + 5], color=ink, lw=1.3)
            ax.text(xv, y0 + 24, lb, fontsize=12.5, color=ink, ha="center")
        for yv, lb in zip(ys, [r"$\frac{1}{5}$", r"$\frac{11}{30}$", r"$\frac{7}{10}$", "1"]):
            ax.text(ox - 32, yv + 4, lb, fontsize=11.5, color=ink, ha="right")
        return 290
    return 0


def render_problem_image(items, out_path, seed_str=""):
    """Render a list of structured items onto a realistic handwritten notebook page."""
    h_seed = int(hashlib.md5((seed_str or out_path).encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(h_seed)
    variant = h_seed % 6

    # Estimate required height dynamically
    est_rows = 1.5
    for kind, content in items:
        if kind == "title":
            est_rows += 1.2
        elif kind in ("text", "indent"):
            est_rows += 1.05
        elif kind == "math":
            est_rows += 1.45
        elif kind == "table":
            est_rows += len(content) * 0.85 + 0.7
        elif kind == "plot":
            est_rows += 5.0
    H = max(1860, int(TOP_MARGIN + est_rows * LINE_SPACING + 160))

    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor="none")
    ax = fig.add_axes([0, 0, 1, 1], facecolor="none")
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    ink = "#1c222e"
    renderer = fig.canvas.get_renderer()
    cur_y = TOP_MARGIN - 8

    def place_text(x, y, s, size, rot_range=0.38):
        s = re.sub(r'\\le(?![a-zA-Z])', r'\\leq', s)
        s = re.sub(r'\\ge(?![a-zA-Z])', r'\\geq', s)
        jx = float(rng.uniform(-3.0, 3.0))
        jy = float(rng.uniform(-1.8, 1.8))
        rot = float(rng.uniform(-rot_range, rot_range))
        t = ax.text(
            x + jx, y + jy, s,
            fontsize=size, color=ink,
            va="baseline", ha="left",
            rotation=rot, rotation_mode="anchor",
        )
        # Auto-fit horizontally so nothing ever overflows right edge
        bbox = t.get_window_extent(renderer=renderer)
        max_right = W - 55
        if bbox.x1 > max_right and bbox.width > 0:
            scale = (max_right - (x + jx)) / bbox.width
            new_size = max(10.5, size * scale * 0.97)
            t.set_fontsize(new_size)
        return t

    for kind, content in items:
        if kind == "title":
            place_text(132, cur_y, content, size=20.5, rot_range=0.28)
            cur_y += LINE_SPACING * 1.15
        elif kind == "text":
            place_text(138, cur_y, content, size=16.5, rot_range=0.38)
            cur_y += LINE_SPACING * 1.02
        elif kind == "indent":
            place_text(165, cur_y, content, size=16.0, rot_range=0.38)
            cur_y += LINE_SPACING * 1.02
        elif kind == "math":
            cur_y += LINE_SPACING * 0.22
            place_text(200, cur_y, content, size=17.5, rot_range=0.32)
            cur_y += LINE_SPACING * 1.22
        elif kind == "table":
            rows = content
            n_rows = len(rows)
            n_cols = max(len(r) for r in rows)
            table_w = min(980, max(540, n_cols * 135))
            col_w = table_w / n_cols
            row_h = 52
            x0 = 165
            y0 = cur_y - 24
            # Draw horizontal & vertical grid lines
            for r_i in range(n_rows + 1):
                yy = y0 + r_i * row_h
                ax.plot([x0, x0 + table_w], [yy, yy], color=ink, lw=1.4)
            for c_i in range(n_cols + 1):
                xx = x0 + c_i * col_w
                ax.plot([xx, xx], [y0, y0 + n_rows * row_h], color=ink, lw=1.4)
            cell_fs = 14.0 if n_cols <= 6 else 12.0
            for r_i, row in enumerate(rows):
                for c_i, val in enumerate(row):
                    cx = x0 + (c_i + 0.5) * col_w + float(rng.uniform(-2, 2))
                    cy = y0 + (r_i + 0.54) * row_h + float(rng.uniform(-1.5, 1.5))
                    ax.text(cx, cy, str(val), fontsize=cell_fs, color=ink, ha="center", va="center")
            cur_y = y0 + n_rows * row_h + LINE_SPACING * 0.85
        elif kind == "plot":
            used_h = _draw_embedded_plot(ax, content, cur_y - 10, ink)
            cur_y += used_h + LINE_SPACING * 0.6

    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba(), dtype=np.uint8).copy()
    plt.close(fig)

    # Fast smooth elastic handwriting displacement (computed at 1/4 res)
    sh, sw = max(8, H // 4), max(8, W // 4)
    dx_s = gaussian_filter(rng.normal(0, 1.0, (sh, sw)).astype(np.float32), sigma=3.5) * 11.0
    dy_s = gaussian_filter(rng.normal(0, 1.0, (sh, sw)).astype(np.float32), sigma=3.5) * 11.0
    dx = np.array(Image.fromarray(dx_s).resize((W, H), Image.BILINEAR))
    dy = np.array(Image.fromarray(dy_s).resize((W, H), Image.BILINEAR))

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    coords = [np.clip(yy + dy, 0, H - 1), np.clip(xx + dx, 0, W - 1)]
    alpha_w = map_coordinates(rgba[:, :, 3].astype(np.float32), coords, order=1, mode="nearest") / 255.0

    # Pen-pressure ink opacity modulation (downsampled)
    iv_s = gaussian_filter(rng.normal(0.91, 0.11, (sh, sw)).astype(np.float32), sigma=4.0)
    ink_var = np.clip(np.array(Image.fromarray(iv_s).resize((W, H), Image.BILINEAR)), 0.72, 1.0)
    alpha = np.clip(alpha_w * ink_var, 0.0, 1.0)[:, :, None]

    # Multiply-style ink absorption into paper albedo
    paper_albedo = _get_paper_albedo(W, H, variant)
    ink_rgb = np.array([28/255.0, 34/255.0, 46/255.0], dtype=np.float32)
    surface = paper_albedo * (1.0 - alpha) + (paper_albedo * ink_rgb * 1.12) * alpha

    # Directional lighting + spine shadow + camera feel
    lighting = _compute_lighting_field(W, H, variant)
    lit = surface * lighting
    iso_noise = rng.normal(0, 0.008, (H, W, 3)).astype(np.float32)
    final_rgb = np.clip((lit + iso_noise) * 255.0, 0, 255).astype(np.uint8)

    img = Image.fromarray(final_rgb, mode="RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.35))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, format="JPEG", quality=88, optimize=True)
    return out_path
