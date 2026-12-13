"""
Generate assets/icon.ico (the red play-button logo) for the .exe and the installer.
Run:  python tools/make_icon.py      (needs Pillow: pip install pillow)
"""
from pathlib import Path

from PIL import Image, ImageDraw

RED = (255, 45, 70, 255)
SIZE = 256

img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([8, 40, SIZE - 8, SIZE - 40], radius=56, fill=RED)
d.polygon([(100, 84), (100, 172), (176, 128)], fill="white")

out = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
out.parent.mkdir(exist_ok=True)
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"Icon written to {out}")
