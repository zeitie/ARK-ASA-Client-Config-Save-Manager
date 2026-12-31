#!/usr/bin/env python3
"""Erzeugt die 4-Bit-Vegetations-Kacheln fuer zwei neue Szene-Ebenen.

    assets/hintergrund_kachel.png   ferne Ebene (kleine Pflanzen/Felsen)
    assets/vordergrund_kachel.png   Vordergrund-Ebene (groessere Pflanzen)

Beide sind nahtlos kachelbar (Umbruch am Kachelende, unterkantenbuendig)
und im Quellmassstab des Landschaftsbilds (Baumhoehe = 110) gerastert;
die Skalierung in die Szene uebernimmt der Laufzeit-Massstab (bg_s).
Nur Python-Stdlib, deterministisch (fester Seed).
"""
import os
import random
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_DIR = os.path.join(ROOT, "assets", "extracted")
OUT_DIR = os.path.join(ROOT, "assets")

SEED = 20261231

# (Datei, Ziel-Massstab) — Massstab = Hoehe der groessten Pflanze der Kachel
TILES = [
    ("hintergrund_kachel.png", [
        ("farn.png", 55), ("strauch_spitz.png", 55), ("strauch_rund.png", 55),
        ("blumenbeet.png", 55),
        ("felsen_moos_klein.png", 55), ("steine_klein.png", 55),
    ], 0.55, (2, 8), 3),      # Faktor: hoechste Pflanze auf 55% der Baumhoehe
    ("vordergrund_kachel.png", [
        ("palme_schmal.png", 95), ("baum_fels.png", 95),
        ("kaktus_saeule.png", 95), ("felsen_moos.png", 95),
        ("binsen.png", 95), ("baumstumpf.png", 95), ("bluete_rosa.png", 95),
    ], 1.05, (12, 34), 2),    # etwas groesser als die Baumreihe, luftiger
]


# ---------------------------------------------------------
# PNG einlesen (RGBA-Pixelmatrix) / schreiben
# ---------------------------------------------------------
def load_png(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"kein PNG: {path}")
    pos, w, h, idat, ct, depth = 8, None, None, bytearray(), None, None
    plte = trns = None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ct = struct.unpack(">IIBB", body[:10])
        elif tag == b"IDAT":
            idat += body
        elif tag == b"PLTE":
            plte = body
        elif tag == b"tRNS":
            trns = body
        pos += 12 + ln
    if ct == 3:                        # indizierte Palette (4-Bit-Assets)
        if depth != 4:
            raise ValueError(f"Erwartet 4-Bit-Index-PNG: {path}")
        n = len(plte) // 3
        pal = [tuple(plte[i * 3:i * 3 + 3]) +
               (trns[i] if trns and i < len(trns) else 255,)
               for i in range(n)]
        raw = zlib.decompress(bytes(idat))
        stride = (w + 1) // 2 + 1
        rows = []
        for y in range(h):
            row = raw[y * stride + 1:(y + 1) * stride]
            line = bytearray()
            for xb in range((w + 1) // 2):
                for idx in (row[xb] >> 4, row[xb] & 15):
                    if xb * 2 + (idx == row[xb] & 15) <= w:
                        line += bytes(pal[idx])
            rows.append(bytes(line[:w * 4]))
        return w, h, [[tuple(line[x:x + 4]) for x in range(0, w * 4, 4)]
                      for line in rows]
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


def scale_to_height(px, target_h):
    """RGBA-Pixelmatrix per Nearest Neighbour auf `target_h` skalieren."""
    h, w = len(px), len(px[0])
    nw = max(1, round(w * target_h / h))
    return [[px[min(h - 1, y * h // target_h)][min(w - 1, x * w // nw)]
             for x in range(nw)] for y in range(target_h)]


def build_tile(items, out_name, height_target, gap_range, rounds):
    """Nahtlose Kachel: Assets unterkantenbuendig, Umbruch am Kachelende."""
    random.seed(SEED)
    scaled = []
    for file, ref_h in items:
        w, h, px = load_png(os.path.join(SRC_DIR, file))
        # Natuerliche Groessenverhaeltnisse erhalten: gemeinsamer Faktor
        # aus der groessten Pflanze der Liste -> Zielhoehe
        factor = height_target / max(ref for _, ref in items)
        scaled.append(scale_to_height(px, max(1, round(h * factor))))

    order = []
    for _ in range(rounds):
        batch = scaled[:]
        random.shuffle(batch)
        order.extend(batch)
    width = sum(len(px[0]) for px in order) \
        + sum(random.randint(*gap_range) for _ in order)

    tile = [bytearray(width * 4) for _ in range(height_target)]
    x0 = 0
    for px in order:
        w, h = len(px[0]), len(px)
        for y in range(h):
            row = tile[height_target - h + y]     # Unterkanten buendig
            src = px[y]
            for x in range(w):
                p = src[x]
                if p[3]:
                    col = (x0 + x) % width         # Umbruch am Kachelende
                    row[col * 4:col * 4 + 4] = bytes(p)
        x0 += w + random.randint(*gap_range)

    path = os.path.join(OUT_DIR, out_name)
    write_png(path, width, height_target, tile)
    print(f"{path}: {width}x{height_target} aus {len(order)} Formen")


def main():
    for out_name, items, factor, gaps, rounds in TILES:
        # items: (Datei, Ref-Hoehe) — Zielhoehe aus Faktor x Ref ableiten
        scaled_items = [(f, r) for f, r in items]
        build_tile(scaled_items, out_name,
                   round(110 * factor), gaps, rounds)


if __name__ == "__main__":
    sys.exit(main())
