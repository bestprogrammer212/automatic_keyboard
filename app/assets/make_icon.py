"""Generiert app/assets/icon.ico mit Pillow – damit kein Binärfile im Repo liegen muss."""
from __future__ import annotations

import os

from PIL import Image, ImageDraw


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1, int(size * 0.06))
    d.rounded_rectangle([pad, pad, size - pad, size - pad],
                        radius=int(size * 0.22), fill=(124, 92, 255, 255))
    margin = size * 0.19
    rows = 3
    gap = size * 0.045
    key_h = (size - 2 * margin - (rows - 1) * gap) / rows
    for r in range(rows):
        cols = 10 if r < 2 else 3
        key_w = (size - 2 * margin - (cols - 1) * gap) / cols
        for c in range(cols):
            x0 = margin + c * (key_w + gap)
            y0 = margin + r * (key_h + gap)
            # eine türkise Akzent-Taste in der Mitte
            fill = (34, 211, 238, 255) if (r, c) == (1, cols // 2) else (255, 255, 255, 235)
            d.rounded_rectangle([x0, y0, x0 + key_w, y0 + key_h],
                                radius=max(1, int(size * 0.05)), fill=fill)
    return img


def main() -> None:
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
    base = draw_icon(256)
    base.save(out, sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("Icon geschrieben:", out)


if __name__ == "__main__":
    main()
