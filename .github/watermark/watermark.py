"""Stamp a big, see-through red "AISHA ALIYU" diagonally across images.

Usage:
  python watermark.py --new                 # watermark every image in this git repo not yet done
  python watermark.py OUTPUT_DIR img.png    # write watermarked copies elsewhere (previews)

--new keeps a list of finished images (by fingerprint) in
.github/watermark/watermarked.txt, so nothing is stamped twice and a
replaced image gets stamped again.
"""
import hashlib
import math
import subprocess
import os
import sys

from PIL import Image, ImageDraw, ImageFont

TEXT = "AISHA ALIYU"
RED = (235, 47, 51)        # brand Scarlet Red #EB2F33
OPACITY = 0.32             # 0 = invisible, 1 = solid
ANGLE = 30                 # degrees, text runs bottom-left to top-right
FONTS = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def font(size):
    for path in FONTS:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit("No bold font found")


def watermark(src, dst):
    img = Image.open(src)
    fmt = img.format
    base = img.convert("RGBA")
    w, h = base.size

    # Text length: big relative to the image, capped for very wide/tall ones.
    length = 0.75 * min(w, 2.5 * h, 2.5 * w if h > w else w)
    probe = font(100)
    pl, pt, pr, pb = probe.getbbox(TEXT)
    f = font(max(10, int(100 * length / (pr - pl))))
    l, t, r, b = f.getbbox(TEXT)
    tw, th = r - l, b - t

    # Draw rows of the name on a big canvas, rotate it, crop to the image.
    side = int(math.hypot(w, h)) + tw
    layer = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fill = RED + (int(255 * OPACITY),)
    gap_x, gap_y = int(tw * 1.35), int(th * 3.2)
    for row, y in enumerate(range(0, side, gap_y)):
        offset = (gap_x // 2) * (row % 2)
        for x in range(-gap_x + offset, side, gap_x):
            d.text((x - l, y - t), TEXT, font=f, fill=fill)
    layer = layer.rotate(ANGLE, resample=Image.BICUBIC)
    cx, cy = (side - w) // 2, (side - h) // 2
    layer = layer.crop((cx, cy, cx + w, cy + h))
    out = Image.alpha_composite(base, layer)

    if fmt == "JPEG":
        out.convert("RGB").save(dst, "JPEG", quality=92)
    else:
        out.save(dst, fmt or "PNG")


MANIFEST = ".github/watermark/watermarked.txt"
EXTS = (".png", ".jpg", ".jpeg", ".webp")


def fingerprint(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def watermark_new():
    done = set()
    if os.path.exists(MANIFEST):
        done = {line.split()[0] for line in open(MANIFEST) if line.strip()}
    files = subprocess.run(["git", "ls-files", "-z"], capture_output=True,
                           text=True, check=True).stdout.split("\0")
    added = []
    for f in files:
        if f.lower().endswith(EXTS) and os.path.exists(f) and fingerprint(f) not in done:
            watermark(f, f)
            added.append(f"{fingerprint(f)}  {f}")
            print("watermarked", f)
    if added:
        os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
        with open(MANIFEST, "a") as fh:
            fh.write("\n".join(added) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--new":
        watermark_new()
    else:
        for f in sys.argv[2:]:
            dst = os.path.join(sys.argv[1], os.path.basename(f))
            watermark(f, dst)
            print("watermarked", dst)
