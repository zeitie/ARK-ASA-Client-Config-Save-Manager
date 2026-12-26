#!/usr/bin/env python3
"""BERG*_SPRITE_1x.png (1 px = 1 Zeichen) -> ASCII-Zeilen + Python-Block.

Leere Zeilen unter der Standlinie werden entfernt, damit alle Teile auf
derselben Grundlinie enden (zusammenhängendes Panorama).
"""
import sys
from PIL import Image

COLORS = {"G": (0, 210, 106), "D": (0, 132, 99), "K": (28, 28, 28)}
FILES = [f"tmp/sprites_png/BERG{i}_SPRITE_1x.png" for i in (1, 2, 3, 4)]


def classify(r, g, b, a):
    if a < 128:
        return "."
    best, bd = ".", 1 << 30
    for k, c in COLORS.items():
        d = (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2
        if d < bd:
            best, bd = k, d
    return best if bd <= 40 ** 2 else "."


def to_ascii(path):
    """PNG -> Zeilen, unten auf die Standlinie (letzte volle Zeile) gekuerzt."""
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    px = img.load()
    rows = ["".join(classify(*px[x, y]) for x in range(w)) for y in range(h)]
    while rows and not rows[-1].strip("."):
        rows.pop()
    return rows


def render(name, rows):
    return "\n".join([f"{name} = ("] +
                     [f'    "{r}",' for r in rows] + [")"])


def block():
    parts = [to_ascii(f) for f in FILES]
    hmax = max(len(p) for p in parts)
    out = []
    for i, rows in enumerate(parts, 1):
        print(f"# {FILES[i - 1]}: {len(rows[0])}x{len(rows)}", file=sys.stderr)
        pad = ["." * len(rows[0])] * (hmax - len(rows))
        out.append(render(f"BERG{i}_SPRITE", pad + rows))
    return "\n\n".join(out)


if __name__ == "__main__":
    print(block())
