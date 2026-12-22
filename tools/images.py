"""Turn the ChatGPT originals in content/images/raw/ into web images in assets/img/ (WebP, two widths each).

Run once after adding or replacing an original:  python tools/images.py
Needs Pillow (pip install pillow). See content/images.md for the prompts and rules.
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "content" / "images" / "raw"
WEB = ROOT / "assets" / "img"
WIDTHS = {"p": (800, 1600), "i": (640, 1200)}  # photos, illustrations


def main() -> None:
    WEB.mkdir(parents=True, exist_ok=True)
    for f in sorted(RAW.glob("trustia-*.png")):
        name = f.stem.removeprefix("trustia-")
        im = Image.open(f).convert("RGB")
        for w in WIDTHS[name[0]]:
            h = round(im.height * w / im.width)
            out = WEB / f"{name}-{w}.webp"
            im.resize((w, h), Image.LANCZOS).save(out, "WEBP", quality=80, method=6)
            print(f"{out.relative_to(ROOT)}  {w}x{h}  {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
