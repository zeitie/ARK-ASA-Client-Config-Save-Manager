#!/usr/bin/env python3
"""Erzeugt eine nahtlos kachelbare Baumreihe aus den 9 extrahierten Baeumen.

Die Baeume werden auf die Hoehe der Baeume im Landschaftsbild
(assets/landschaft_endlos.png, Quellmassstab) skaliert und in einem
kontinuierlichen, zufaelligen Mix angeordnet; Formen, die ueber das
Kachelende hinausragen, werden auf die andere Seite umgebrochen -
die Kachel ist dadurch ohne Stoss aneinanderreihbar.

Ergebnis: assets/baeume_kachel.png (transparenter Hintergrund).

Nur Python-Stdlib.  Deterministisch (fester Seed).
"""
import os
import random
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SOURCE_DIR = os.path.join(ROOT, "tmp", "bäume")   # 9 Einzeldateien
OUT_FILE = os.path.join(ROOT, "assets", "baum_kachel.png")
LANDSCAPE_FILE = os.path.join(ROOT, "assets", "landschaft_endlos.png")

TREE_TARGET_H = 110   # Baumhoehe im Landschaftsquellbild (ueber dem Grasband)
GAP_MIN, GAP_MAX = 4, 20   # kontinuierlicher Mix: kleine Luecken
ROUNDS = 2            # Mischung: so viele Durchlaeufe durch die 9 Baeume
SEED = 20261231       # fester Seed -> deterministisches Ergebnis


# ---------------------------------------------------------
# PNG lesen/schreiben (RGBA, Filter 0-4) - Stdlib
# ---------------------------------------------------------
def load_png(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"kein PNG: {path}")
    pos, w, h, idat, ct = 8, None, None, bytearray(), None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ct = struct.unpack(">IIBB", body[:10])
        elif tag == b"IDAT":
            idat += body
        pos += 12 + ln
    if depth != 8 or ct not in (2, 6):
        raise ValueError(f"nicht unterstuetztes PNG-Format: {path}")
    bpp = 4 if ct == 6 else 3
    raw = zlib.decompress(bytes(idat))
    stride = w * bpp
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        flt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if flt == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif flt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif flt == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif flt == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        rows.append(bytes(line))
    if bpp == 3:
        rows = [b"".join(row[x:x + 3] + b"\xff" for x in range(0, stride, 3))
                for row in rows]
    # RGBA-Pixelmatrix (Zeilen = Sequenzen von (r, g, b, a)-Tupeln)
    return w, h, [[tuple(row[x:x + 4]) for x in range(0, w * 4, 4)]
                  for row in rows]


def write_png(path, w, h, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw))
           + chunk(b"IEND", b""))
    open(path, "wb").write(png)


def strip_unrooted(px):
    """Entfernt alle Pixel-Gruppen, die den Boden nicht beruehren.

    Boden = unterste Zeile mit opaken Pixeln des Baums.  Uebrig bleiben
    nur mit dem Boden verbundene Teile - freischwebende Ranken-Perlen,
    abgerissene Kronen- und Ast-Fragmente (die beim Skalieren entstehen
    koennen) werden transparent.  Alle Baeume stehen danach sicher mit
    Wurzeln/unterem Stamm auf derselben Hoehe.
    """
    h, w = len(px), len(px[0])
    bottom = next((y for y in range(h - 1, -1, -1)
                   if any(p[3] > 40 for p in px[y])), h - 1)
    seen = [[False] * w for _ in range(h)]
    stack = []
    for x in range(w):
        if px[bottom][x][3] > 40:
            seen[bottom][x] = True
            stack.append((x, bottom))
    while stack:
        x, y = stack.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if (0 <= nx < w and 0 <= ny < h and not seen[ny][nx]
                        and px[ny][nx][3] > 40):
                    seen[ny][nx] = True
                    stack.append((nx, ny))
    return [[p if seen[y][x] else (0, 0, 0, 0)
             for x, p in enumerate(row)] for y, row in enumerate(px)]


def scale_to_height(px, target_h):
    """RGBA-Pixelmatrix per Nearest Neighbour auf `target_h` skalieren."""
    h, w = len(px), len(px[0])
    nh = max(1, target_h)
    nw = max(1, round(w * nh / h))
    return [[px[min(h - 1, y * h // nh)][min(w - 1, x * w // nw)]
             for x in range(nw)] for y in range(nh)]


def main():
    random.seed(SEED)
    files = sorted(f for f in os.listdir(SOURCE_DIR) if f.endswith(".png"))
    trees = []
    for name in files:
        w, h, rows = load_png(os.path.join(SOURCE_DIR, name))
        rows = strip_unrooted(rows)
        trees.append((name, scale_to_height(rows, TREE_TARGET_H)))

    # Mischung: zwei gemischte Durchlaeufe, kleine Luecken -> kontinuierlich
    order = []
    for _ in range(ROUNDS):
        batch = trees[:]
        random.shuffle(batch)
        order.extend(batch)
    width = sum(len(px[0]) for _, px in order) \
        + sum(random.randint(GAP_MIN, GAP_MAX) for _ in order)

    height = TREE_TARGET_H
    tile = [bytearray(width * 4) for _ in range(height)]
    x0 = 0
    for name, px in order:
        w, h = len(px[0]), len(px)
        for y in range(h):
            row = tile[height - h + y]     # Unterkanten buendig
            src = px[y]
            for x in range(w):
                px4 = src[x]               # RGBA-Tupel
                if px4[3]:
                    col = (x0 + x) % width   # Umbruch am Kachelende
                    row[col * 4:col * 4 + 4] = bytes(px4)
        x0 += w + random.randint(GAP_MIN, GAP_MAX)

    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    write_png(OUT_FILE, width, height,
              [bytes(row) for row in tile])
    print(f"{OUT_FILE}: {width}x{height} aus {len(order)} Baeumen "
          f"(Hoehe {TREE_TARGET_H}px, Seed {SEED})")


if __name__ == "__main__":
    sys.exit(main())
