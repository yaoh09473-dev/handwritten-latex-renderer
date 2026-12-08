"""一键下载开源手写字体到 fonts/ 目录（默认下载钟齐志莽行书 + Caveat）。"""

import argparse
import os
import urllib.request

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")

DEFAULT_FONTS = {
    "ZhiMangXing-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/zhimangxing/ZhiMangXing-Regular.ttf",
    "Caveat.ttf": "https://github.com/google/fonts/raw/main/ofl/caveat/Caveat%5Bwght%5D.ttf",
}

EXTRA_FONTS = {
    "Yozai-Regular.ttf": "https://github.com/lxgw/yozai-font/releases/download/v0.868/Yozai-Regular.ttf",
    "Handlee-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/handlee/Handlee-Regular.ttf",
}


def download_all(include_extra: bool = False) -> None:
    os.makedirs(FONT_DIR, exist_ok=True)
    targets = dict(DEFAULT_FONTS)
    if include_extra:
        targets.update(EXTRA_FONTS)

    for name, url in targets.items():
        dst = os.path.join(FONT_DIR, name)
        if os.path.exists(dst) and os.path.getsize(dst) > 10_000:
            print(f"[skip] {name}")
            continue
        print(f"[download] {name} ...")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(dst, "wb") as out:
            out.write(resp.read())
        print(f"[ok] {name} ({os.path.getsize(dst) / 1024:.1f} KB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="下载手写字体")
    parser.add_argument("--extra", action="store_true", help="同时下载备选字体（悠哉手写体 + Handlee）")
    args = parser.parse_args()
    download_all(include_extra=args.extra)
