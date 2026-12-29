#!/usr/bin/env python3
"""Einfache Baum-/Strauch-Vorlagen als 3-Bit-Sprites erzeugen.

Intern wird mit G = Koerper, D = Schattierung, K = Kontur und '.' = leer
gezeichnet. Die Ausgabe sind direkt gepackte _PACKED-Eintraege mit eigener
RGB-Palette, optional kommt eine PNG-Vorschau hinzu.
"""
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack_sprites as pk                                  # noqa: E402

COLORS = {"G": (0, 210, 106), "D": (0, 132, 99), "K": (28, 28, 28)}


# -- Silhouetten ------------------------------------------------------
def conifer(w, h, trunk=2, period=4):
    cx = (w - 1) / 2

    def inside(x, y):
        if y >= h - trunk:                       # Stamm
            return abs(x - cx) <= (trunk - 1) / 2
        t = (y + 1) / max(1, h - trunk)
        half = 0.4 + (w / 2 - 0.9) * t ** 0.85
        if y % period == period - 1:             # Zacken
            half -= 0.9 + period / 4
        return abs(x - cx) <= half
    return inside


def broadleaf(w, h, trunk=6, lobes=False):
    cx = (w - 1) / 2
    crown = h - trunk
    ry = (crown - 1) / 2
    rx = w / 2 - 0.6

    def inside(x, y):
        if y >= crown:                           # Stamm
            return abs(x - cx) <= 0.6
        e = ((x - cx) / rx) ** 2 + ((y - (crown - 1) / 2) / ry) ** 2
        if e <= 1.0:
            return True
        if lobes:                                # zweite Kronenkuppe
            lx, ly, lr = cx + rx * 0.45, ry * 0.55, ry * 0.55
            if ((x - lx) / lr) ** 2 + ((y - ly) / lr) ** 2 <= 1.0:
                return True
        return False
    return inside


def bush(w, h, four=False):
    lumps = ((w * 0.28, h * 0.55, h * 0.42), (w * 0.52, h * 0.42, h * 0.52),
             (w * 0.76, h * 0.58, h * 0.38))
    if four:
        lumps += ((w * 0.42, h * 0.72, h * 0.30),)

    def inside(x, y):
        for cxx, cyy, r in lumps:
            if ((x - cxx) / r) ** 2 + ((y - cyy) / r) ** 2 <= 1.0:
                return True
        return False
    return inside


def gras(w, h):
    """Kleiner Grasbusch: unten breit, oben ausgefranst."""

    def inside(x, y):
        cx = (w - 1) / 2
        t = y / (h - 1)                          # 0 = oben, 1 = Standlinie
        half = 0.4 + (w / 2 - 0.8) * t ** 0.6
        if t < 0.55 and (x * 7 + y * 3) % 5 < 2:   # ausgefranste Spitzen
            half += 1.2
        return abs(x - cx) <= half
    return inside


# -- Kontur + Schattierung --------------------------------------------
def draw(w, h, inside):
    grid = [["." for _ in range(w)] for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if inside(x, y):
                grid[y][x] = "G"
    # Kontur: leere Zelle mit gefuelltem Nachbarn
    out = [row[:] for row in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] != ".":
                continue
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] != ".":
                    out[y][x] = "K"
                    break
    # Schattierung: innen liegende rechte/untere Kante
    for y in range(h):
        for x in range(w):
            if out[y][x] != "G":
                continue
            for dy, dx in ((0, 1), (1, 0)):
                ny, nx = y + dy, x + dx
                if not (0 <= ny < h and 0 <= nx < w) or out[ny][nx] == "K":
                    out[y][x] = "D"
                    break
    return ["".join(r) for r in out]


# 1x-Fassung: doppelte Zellenzahl-Aufloesung nicht noetig, bleibt wie gehabt
SPRITES_1X = [
    ("TANNE_GROSS", 15, 28, lambda w, h: conifer(w, h)),
    ("TANNE_KLEIN", 11, 18, lambda w, h: conifer(w, h)),
    ("BAUM_GROSS", 19, 26, lambda w, h: broadleaf(w, h)),
    ("STRAUCH_GROSS", 19, 12, lambda w, h: bush(w, h)),
    ("STRAUCH_KLEIN", 13, 9, lambda w, h: bush(w, h)),
    ("GRAS", 13, 9, lambda w, h: gras(w, h)),
]

# 2x-Fassung (Mittelgrund): doppelte Maße, feinere Zacken, zusaetzliche
# Kronenkuppe/Ballen - also neue Entwuerfe, keine Vergroesserung der 1x-Daten
SPRITES_2X = [
    ("TANNE_GROSS_2X", 30, 56, lambda w, h: conifer(w, h, trunk=3, period=7)),
    ("TANNE_KLEIN_2X", 22, 36, lambda w, h: conifer(w, h, trunk=2, period=6)),
    ("BAUM_GROSS_2X", 38, 52, lambda w, h: broadleaf(w, h, trunk=10, lobes=True)),
    ("STRAUCH_GROSS_2X", 38, 24, lambda w, h: bush(w, h, four=True)),
    ("STRAUCH_KLEIN_2X", 26, 18, lambda w, h: bush(w, h)),
    ("GRAS_2X", 26, 18, lambda w, h: gras(w, h)),
]

SPRITES = SPRITES_1X + SPRITES_2X


def png(rows, scale=8, bg=(20, 26, 23)):
    w, h = len(rows[0]), len(rows)
    mat = []
    for r in rows:
        line = []
        for ch in r:
            line += [COLORS.get(ch, bg)] * scale
        mat += [line] * scale
    hh, ww = len(mat), len(mat[0])
    raw = b"".join(b"\x00" + bytes(v for px in row for v in (*px, 255))
                   for row in mat)

    def chunk(t, d):
        c = t + d
        return (struct.pack(">I", len(d)) + c +
                struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF))
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", ww, hh, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    gruppe = SPRITES
    if "--1x" in sys.argv:
        gruppe = SPRITES_1X
    elif "--2x" in sys.argv:
        gruppe = SPRITES_2X
    made = []
    entries = {}
    for name, w, h, fn in gruppe:
        rows = draw(w, h, fn(w, h))
        made.append((name, rows))
        indexed = tuple(bytes(pk.CHARS.index(ch) for ch in row) for row in rows)
        entries[name] = pk.pack(indexed, pk.BASE_COLORS)
        print(f"# {name}: {w} x {h}", file=sys.stderr)
    print(pk.dict_body(entries))
    if "--png" in sys.argv:
        breite = sum(len(r[0]) for _, r in made) + 4 * len(made)
        hoehe = max(len(r) for _, r in made)
        streifen = [["."] * breite for _ in range(hoehe)]
        x = 0
        for _, rows in made:
            for y, r in enumerate(rows):
                for i, ch in enumerate(r):
                    streifen[hoehe - len(rows) + y][x + i] = ch
            x += len(rows[0]) + 4
        open("/tmp/blueprint_trees%s.png" % ("_2x" if gruppe is SPRITES_2X else ""), "wb").write(
            png(["".join(r) for r in streifen]))
        print("Vorschau geschrieben", file=sys.stderr)
