"""Subtitle drawing for render.py. render(text, style) returns a float RGBA array (H, W, 4) in 0..1
at the frame size; style arrives as "<name>@<W>x<H>". Change STYLES for the look. Its sizes are fractions of
the frame height, and bottom is the space under the text block. A line wider than WIDTH of the frame
is drawn smaller to fit. It runs in
worker processes, so it stays a top-level function that reads nothing from render.py."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import contact_sheet

WIDTH = 0.92
STYLES = {
    "sub": {"size": 0.048, "bottom": 0.07, "fill": (255, 255, 255, 255), "stroke": (0, 0, 0, 220),
            "stroke_w": 0.0045, "gap": 0.012},
    "title": {"size": 0.085, "bottom": 0.42, "fill": (255, 255, 255, 255), "stroke": (0, 0, 0, 160),
              "stroke_w": 0.004, "gap": 0.02},
}


def render(text, style):
    name, _, frame = style.partition("@")
    if name not in STYLES:
        raise ValueError(f"style {name!r} is not in subs.py STYLES ({', '.join(STYLES)})")
    w, h = map(int, frame.split("x"))
    st = STYLES[name]
    stroke, gap = max(1, round(h * st["stroke_w"])), round(h * st["gap"])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    path = next((f for f in contact_sheet.FONTS if os.path.exists(f)), None)
    if path is None:
        raise RuntimeError("no Korean font found; add one to contact_sheet.FONTS")
    size = round(h * st["size"])
    while True:
        face = ImageFont.truetype(path, size)
        x0, y0, x1, y1 = d.multiline_textbbox((0, 0), text, font=face, stroke_width=stroke, spacing=gap,
                                              align="center")
        if x1 - x0 <= WIDTH * w or size <= 8:
            break
        size = max(8, int(size * WIDTH * w / (x1 - x0)))
    at = ((w - (x1 - x0)) / 2 - x0, h * (1 - st["bottom"]) - (y1 - y0) - y0)
    d.multiline_text(at, text, font=face, fill=st["fill"], stroke_width=stroke, stroke_fill=st["stroke"],
                     spacing=gap, align="center")
    return np.asarray(im, dtype=np.float32) / 255
