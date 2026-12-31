#!/usr/bin/env python3
"""Extrahiert Assets (Dinos, Pflanzen, Felsen, ...) aus einem Sprite-Sheet.

Erzeugt je Asset eine eigene PNG-Datei mit 4 Bit Farbtiefe (indizierte
Palette: 7 Farben + Transparenz, Index 0 = transparent).

Schritte: verbundene Komponenten (8-Nachbarn) ueber dem Alpha-Kanal
finden, Komponenten an Inselfragmenten (Augen, Eier-Gruppen) ueber ihre
Bounding-Boxes zusammenfuehren,_crop und auf maximal 7 Farben quantisieren
(aehnliche Farben werden gewichtet verschmolzen, Kanten-Pixel mit
Alpha <= ALPHA_DROP gelten als transparent).

    python3 tools/extract_assets.py [quelle.png] [zielordner]

Nur Python-Stdlib.  Deterministisch.
"""
import os
import struct
import sys
import zlib
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

DEFAULT_SRC = os.path.join(
    ROOT, "tmp", "prehistoric-8-bit-pixel-art-dinosaurs-game-assets_klein.png")
DEFAULT_DST = os.path.join(ROOT, "tmp", "assets_4bit")

ALPHA_DROP = 40          # darunter: Pixel gilt als transparent
AREA_MIN = 6             # kleinere Restflecken werden verworfen
INSIDE_MARGIN = 3        # Insel nur, wenn so weit im Traeger-BBox innen
NAMES = {                 # Kennung je Extraktions-Reihenfolge (oben-links zuerst)
    "asset_01": "kaktus_saeule",
    "asset_02": "dino_brachiosaurus_gruen",
    "asset_03": "dino_trex",
    "asset_04": "bluete_orange",
    "asset_05": "dino_plesiosaurier",
    "asset_06": "hecke",
    "asset_07": "strauch_spitz",
    "asset_08": "palme_hoch",
    "asset_09": "gras_bueschel",
    "asset_10": "farn",
    "asset_11": "dino_ankylosaurus",
    "asset_12": "palme_schmal",
    "asset_13": "felsen_moos",
    "asset_14": "dino_pteranodon",
    "asset_15": "dino_diplodocus",
    "asset_16": "strauch_rund",
    "asset_17": "baumstumpf",
    "asset_18": "dino_mosasaurus",
    "asset_19": "felsen_moos_klein",
    "asset_20": "baum_laube",
    "asset_21": "kaktus_klein",
    "asset_22": "dino_triceratops",
    "asset_23": "baum_bluete",
    "asset_24": "mammut",
    "asset_25": "felsen_hell",
    "asset_26": "binsen",
    "asset_27": "dino_stegosaurus",
    "asset_28": "dino_raptor",
    "asset_29": "steine_klein",
}


# ---------------------------------------------------------
# PNG einlesen (RGBA-Pixelmatrix)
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
    return w, h, [[tuple(row[x:x + 4]) for x in range(0, w * 4, 4)]
                  for row in rows]


# ---------------------------------------------------------
# Komponenten finden und zusammenfuehren
# ---------------------------------------------------------
def components(px):
    """8-Nachbarn-Komponenten des Alpha-Kanals: Liste von (pixel, bbox)."""
    h, w = len(px), len(px[0])
    seen = [[False] * w for _ in range(h)]
    out = []
    for sy in range(h):
        row = px[sy]
        for sx in range(w):
            if seen[sy][sx] or row[sx][3] <= ALPHA_DROP:
                continue
            stack = [(sx, sy)]
            seen[sy][sx] = True
            pixels = []
            while stack:
                x, y = stack.pop()
                pixels.append((x, y))
                for ny in (y - 1, y, y + 1):
                    if not 0 <= ny < h:
                        continue
                    for nx in (x - 1, x, x + 1):
                        if (not seen[ny][nx] and 0 <= nx < w
                                and px[ny][nx][3] > ALPHA_DROP):
                            seen[ny][nx] = True
                            stack.append((nx, ny))
            xs = [p[0] for p in pixels]
            ys = [p[1] for p in pixels]
            out.append((pixels, (min(xs), min(ys), max(xs), max(ys))))
    return out


def merge(components_):
    """Komponenten zu Assets zusammenfuehren.

    Einzige Regel: eine Komponente, deren BBox vollstaendig in der BBox
    einer anderen liegt (Inseln wie Augen, Eier-Gruppen), gehoert zum
    Traeger.  Ueberlappende BBoxes getrennter Assets (uebereinander
    stehende Figuren) werden dagegen NICHT verschmolzen.
    """
    groups = list(range(len(components_)))

    def find(i):
        while groups[i] != i:
            groups[i] = groups[groups[i]]
            i = groups[i]
        return i

    def box_of(root, boxes):
        return boxes[root]

    changed = True
    while changed:
        changed = False
        boxes = {}
        for i, (_, bbox) in enumerate(components_):
            r = find(i)
            if r not in boxes:
                boxes[r] = bbox
            else:
                x0, y0, x1, y1 = boxes[r]
                bx0, by0, bx1, by1 = bbox
                boxes[r] = (min(x0, bx0), min(y0, by0),
                            max(x1, bx1), max(y1, by1))
        roots = sorted(boxes)
        for a in range(len(roots)):
            for b in range(a + 1, len(roots)):
                ra, rb = roots[a], roots[b]
                if find(ra) == find(rb):
                    continue
                if inside(boxes[ra], boxes[rb]):
                    groups[ra] = rb
                elif inside(boxes[rb], boxes[ra]):
                    groups[rb] = ra
                else:
                    continue
                changed = True
                break
            if changed:
                break
    merged = {}
    for i, (pixels, _) in enumerate(components_):
        merged.setdefault(find(i), []).extend(pixels)
    assets = []
    for pixels in merged.values():
        if len(pixels) < AREA_MIN:
            continue
        xs = [p[0] for p in pixels]
        ys = [p[1] for p in pixels]
        assets.append((pixels, (min(xs), min(ys), max(xs), max(ys))))
    assets.sort(key=lambda a: (a[1][1], a[1][0]))   # oben-links zuerst
    return assets


def inside(a, b):
    """BBox a vollstaendig IN BBox b - mit INSIDE_MARGIN Abstand zum Rand.

    Nur wirklich umschlossene Teile (Augen, Nasenloecher) gelten als
    Insel; kleine Nachbar-Assets (Kakteen, Blumen), die am BBox-Rand
    eines grossen Assets stehen, bleiben eigenstaendig.
    """
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return (ax0 >= bx0 + INSIDE_MARGIN and ax1 <= bx1 - INSIDE_MARGIN
            and ay0 >= by0 + INSIDE_MARGIN and ay1 <= by1 - INSIDE_MARGIN)


# ---------------------------------------------------------
# Quantisierung auf max. 7 Farben + Transparenz
# ---------------------------------------------------------
def quantize(pixels, px, origin):
    """Farben quantisieren: hoechstens 7 Cluster (Lloyd-Iterationen).

    `pixels` enthaelt absolute Bild-Koordinaten; das Ergebnis ist auf
    `origin` (BBox-Oberecke) relativiert.  Antialiasing-Kanten erzeugen
    tausende Einzelfarben - deshalb werden diese ab einer Grenze grob
    gerastert, damit die Cluster-Bildung schnell bleibt.
    """
    x_off, y_off = origin
    counts = Counter(px[y][x][:3] for x, y in pixels
                     if px[y][x][3] > ALPHA_DROP)
    if len(counts) > 400:                     # grobes Raster (8er-Stufen)
        snapped = Counter()
        for (r, g, b), n in counts.items():
            snapped[(min(255, r // 8 * 8 + 4), min(255, g // 8 * 8 + 4),
                     min(255, b // 8 * 8 + 4))] += n
        counts = snapped
    colors = list(counts)
    weights = [counts[c] for c in colors]
    order = sorted(range(len(colors)), key=lambda i: -weights[i])
    centers = [list(colors[i]) for i in order[:7]]
    for _ in range(12):
        sums = [[0, 0, 0, 0] for _ in centers]
        for c, wt in zip(colors, weights):
            k = min(range(len(centers)),
                    key=lambda kk: sum((centers[kk][t] - c[t]) ** 2
                                       for t in range(3)))
            s = sums[k]
            s[0] += c[0] * wt
            s[1] += c[1] * wt
            s[2] += c[2] * wt
            s[3] += wt
        moved = [[round(s[t] / s[3]) for t in range(3)]
                 for s in sums if s[3]]
        if moved:
            centers = moved
    palette = [tuple(c) for c in centers]

    def nearest(color):
        return min(range(len(palette)),
                   key=lambda k: sum((palette[k][t] - color[t]) ** 2
                                     for t in range(3)))

    indexed = [(x - x_off, y - y_off, nearest(px[y][x][:3]))
               for x, y in pixels if px[y][x][3] > ALPHA_DROP]
    return palette, indexed


def as_dict(indexed):
    return dict(((x, y), i) for x, y, i in indexed)

    indexed = [(x, y, nearest((r, g, b)))
               for x, y, (r, g, b, a) in pixels if a > ALPHA_DROP]
    return palette, indexed


# ---------------------------------------------------------
# 4-Bit-PNG schreiben (Farbtyp 3, Index 0 = transparent)
# ---------------------------------------------------------
def write_png4(path, w, h, indexed, palette):
    """indexed: dict {(x, y): Farbindex}; Index 0 = transparent."""
    colors = [(0, 0, 0)] + palette                    # Index 0: transparent
    plte = b"".join(struct.pack("3B", *c) for c in colors)
    trns = b"\x00" + b"\xff" * len(palette)

    row_bytes = (w + 1) // 2
    raw = bytearray()
    index_of = indexed
    for y in range(h):
        raw.append(0)                                 # Filter 0
        for byte in range(row_bytes):
            hi = index_of.get((byte * 2, y), 0)
            lo = index_of.get((byte * 2 + 1, y), 0)
            raw.append((hi << 4) | lo)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 4, 3, 0, 0, 0))
           + chunk(b"PLTE", plte)
           + chunk(b"tRNS", trns)
           + chunk(b"IDAT", zlib.compress(bytes(raw)))
           + chunk(b"IEND", b""))
    open(path, "wb").write(png)


# ---------------------------------------------------------
# Kontaktbogen zur Sichtpruefung
# ---------------------------------------------------------
def contact_sheet(pngs, path):
    """Raster-Kontaktbogen (mehrere Assets je Zeile) zur Sichtpruefung."""
    G, Z, COLS = 8, 2, 4
    imgs = []
    for name, w, h, indexed, palette in pngs:
        colors = [(0, 0, 0, 0)] + [(r, g, b, 255) for r, g, b in palette]
        px = [[colors[indexed.get((x, y), 0)] for x in range(w)]
              for y in range(h)]
        imgs.append((name, w, h, px))
    cell_w = max(w for _, w, _, _ in imgs) * Z + G
    cell_h = max(h for _, _, h, _ in imgs) * Z + G
    rows = (len(imgs) + COLS - 1) // COLS
    W, H = COLS * cell_w + G, rows * cell_h + G
    sheet = [[(24, 26, 23, 255)] * W for _ in range(H)]
    for i, (name, w, h, px) in enumerate(imgs):
        gx = G + (i % COLS) * cell_w
        gy = G + (i // COLS) * cell_h
        for yy in range(h):
            for xx in range(w):
                c = px[yy][xx]
                if c[3]:
                    for dy in range(Z):
                        for dx in range(Z):
                            sheet[gy + yy * Z + dy][gx + xx * Z + dx] = c
    raw = b"".join(b"\x00" + b"".join(struct.pack("4B", *p) for p in row)
                   for row in sheet)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw))
           + chunk(b"IEND", b""))
    open(path, "wb").write(png)


# ---------------------------------------------------------
def main():
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    dst = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DST
    w, h, px = load_png(src)
    print(f"Quelle: {src} ({w}x{h})")

    assets = merge(components(px))
    print(f"{len(assets)} Assets erkannt")

    os.makedirs(dst, exist_ok=True)
    written = []
    for i, (pixels, (x0, y0, x1, y1)) in enumerate(assets, 1):
        aw, ah = x1 - x0 + 1, y1 - y0 + 1
        palette, indexed = quantize(pixels, px, (x0, y0))
        name = NAMES.get(f"asset_{i:02d}", f"asset_{i:02d}")
        path = os.path.join(dst, f"{name}.png")
        write_png4(path, aw, ah, as_dict(indexed), palette)
        written.append((name, aw, ah, as_dict(indexed), palette))
        print(f"  {name}.png  {aw}x{ah}  {len(palette)} Farben")
    sheet = os.path.join(dst, "_kontaktbogen.png")
    contact_sheet(written, sheet)
    print(f"Kontaktbogen: {sheet}")


if __name__ == "__main__":
    sys.exit(main())
