"""Make a multi-size Windows .ico from a square PNG app icon.

Usage: python packaging/save-garage/make_ico.py <in.png> <out.ico>
"""
import sys

from PIL import Image

SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: make_ico.py <in.png> <out.ico>", file=sys.stderr)
        return 1
    src, out = sys.argv[1], sys.argv[2]
    img = Image.open(src).convert("RGBA")
    img.save(out, format="ICO", sizes=SIZES)
    print("Wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
