"""Download open-source handwriting fonts (LongCang & Kalam) from Google Fonts."""
import os
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS_DIR = os.path.join(REPO_ROOT, "fonts")
os.makedirs(FONTS_DIR, exist_ok=True)

FONTS = {
    "LongCang-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/longcang/LongCang-Regular.ttf",
    "Kalam-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/kalam/Kalam-Regular.ttf",
}

for fname, url in FONTS.items():
    dst = os.path.join(FONTS_DIR, fname)
    if os.path.exists(dst):
        print(f"[skip] {fname} already exists")
        continue
    print(f"[download] {fname} ...")
    urllib.request.urlretrieve(url, dst)
    print(f"[done] saved to {dst}")
