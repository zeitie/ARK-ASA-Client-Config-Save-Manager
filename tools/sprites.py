#!/usr/bin/env python3
"""Sprites aus ccm.py als PNG exportieren bzw. bearbeitete PNGs zurueckpacken.

Die Bilddaten liegen in ccm.py gepackt (_PACKED: 1 Byte je Pixel, zlib +
Base85).  Dieses Werkzeug entpackt sie zu PNGs, damit sie in einem
Zeichenprogramm bearbeitet werden koennen, und packt sie danach wieder ein.

    python3 tools/sprites.py export [--scale 12]
        tmp/sprites_png/<NAME>.png          transparent, 1 Zeichen = <scale> px
        tmp/sprites_png/<NAME>_1x.png       1 Zeichen = 1 px
        tmp/sprites_png/<NAME>_dunkel.png   Vorschau in App-Farben auf BG
        tmp/sprites_png/uebersicht_<gruppe>.png

    python3 tools/sprites.py import <datei.png> [--as NAME] [--apply]
        liest die PNG (Zellgroesse automatisch), zeigt das Ergebnis und
        ersetzt mit --apply den Eintrag in ccm.py.  --as NAME waehlt den
        Ziel-Sprite, wenn der Dateiname nicht dem Konstantennamen entspricht
        (z. B. BRONTOSAURUS_SPRITE_1.5x_1.png -> BRONTO_SPRITE_1)

    python3 tools/sprites.py check       # Roundtrip aller Sprites pruefen
    python3 tools/sprites.py list        # Namen, Masse, Groesse des Blobs

Farben der bearbeitbaren Dateien: G = #00d26a, D = #008463, K = #1c1c1c.
"""
import ast
import base64
import os
import re
import sys
import zlib
from math import gcd

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack_sprites as pk                                    # noqa: E402

CCM = pk.CCM
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "tmp", "sprites_png")
BG = (20, 26, 23)
LINE = (51, 64, 58)
BASE = {"G": (0, 210, 106), "D": (0, 132, 99), "K": (28, 28, 28)}
CHARS = pk.CHARS

# Anzeigefarben wie in ccm.py (DINO_COLORS / BERG_COLORS / TREE_COLORS)
PALETTES = {
    "Dinos": BASE,
    "Berge": {"G": (0, 118, 60), "D": (0, 74, 56), "K": (14, 20, 18)},
    "Baeume 1x": {"G": (0, 172, 88), "D": (0, 106, 78), "K": (22, 28, 26)},
    "Baeume 2x": {"G": (0, 172, 88), "D": (0, 106, 78), "K": (22, 28, 26)},
}


# -- ccm.py lesen/schreiben -------------------------------------------
def read_ccm():
    return open(CCM, encoding="utf-8").read()


def read_packed(src=None):
    src = src or read_ccm()
    i = src.index("_PACKED = {")
    j = src.index("\n}\n", i) + 3
    return ast.literal_eval(src[src.index("=", i) + 1:j])


def rows_of(w, h, blob):
    raw = zlib.decompress(base64.b85decode(blob))
    return ["".join(CHARS[v] for v in raw[y * w:(y + 1) * w]) for y in range(h)]


def group_of(name):
    for title, names in pk.GROUPS:
        if name in [n for n, _ in names]:
            return title.split(" (")[0]
    return "?"


# -- PNG <-> Zeilen ---------------------------------------------------
def to_image(rows, scale, palette=BASE, background=None):
    w, h = len(rows[0]), len(rows)
    img = Image.new("RGBA", (w * scale, h * scale),
                    background if background else (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in palette:
                continue
            c = palette[ch] + (255,)
            for dy in range(scale):
                for dx in range(scale):
                    px[x * scale + dx, y * scale + dy] = c
    return img


def cell_size(img):
    w, h = img.size
    px = img.load()
    g = 0
    for y in range(h):
        run = 1
        for x in range(1, w):
            if px[x, y] == px[x - 1, y]:
                run += 1
            else:
                g = gcd(g, run)
                run = 1
        g = gcd(g, run)
    return max(1, g)


def to_ascii(path, scale=0):
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    px = img.load()
    if not scale:
        scale = cell_size(img) if w > 40 else 1
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    bgs = [(c[0], c[1], c[2]) for c in corners if c[3] >= 128]
    rows = []
    for gy in range(h // scale):
        row = []
        for gx in range(w // scale):
            counts = {}
            for dy in range(scale):
                for dx in range(scale):
                    r, g, b, a = px[gx * scale + dx, gy * scale + dy]
                    if a < 128:
                        continue
                    best, bd = "G", 1 << 30
                    for k, c in BASE.items():
                        d = (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2
                        if d < bd:
                            best, bd = k, d
                    if bd > 6 ** 2 and any(abs(r - cr) <= 12 and
                                           abs(g - cg) <= 12 and
                                           abs(b - cb) <= 12 for cr, cg, cb in bgs):
                        continue
                    counts[best] = counts.get(best, 0) + 1
            half = scale * scale / 2
            row.append("." if sum(counts.values()) < half
                       else max(counts, key=counts.get))
        rows.append("".join(row))
    return rows


def strip_name(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem.startswith("uebersicht"):
        return None
    return re.split(r"_(?:1x|dunkel)$", stem)[0]


# -- Befehle ----------------------------------------------------------
def cmd_list():
    packed = read_packed()
    for name, (w, h, blob) in packed.items():
        print(f"{name:20s} {w:3d} x {h:3d}  {len(blob):5d} Zeichen  "
              f"({group_of(name)})")
    print(f"{len(packed)} Sprites")


def cmd_export(scale):
    os.makedirs(OUT_DIR, exist_ok=True)
    packed = read_packed()
    groups = {}
    for name, (w, h, blob) in packed.items():
        rows = rows_of(w, h, blob)
        g = group_of(name)
        pal = PALETTES.get(g, BASE)
        to_image(rows, scale).save(os.path.join(OUT_DIR, f"{name}.png"))
        to_image(rows, 1).save(os.path.join(OUT_DIR, f"{name}_1x.png"))
        to_image(rows, scale, pal, BG + (255,)).save(
            os.path.join(OUT_DIR, f"{name}_dunkel.png"))
        groups.setdefault(g, []).append(rows)
        print(f"{name}: {w} x {h} Zellen")
    for g, allrows in groups.items():
        pad = 8
        bw = sum(len(r[0]) + pad for r in allrows) + pad
        bh = max(len(r) for r in allrows) + 2 * pad
        sheet = Image.new("RGBA", (bw, bh), BG + (255,))
        x = pad
        for rows in allrows:
            img = to_image(rows, 1, PALETTES.get(g, BASE), BG + (255,))
            sheet.alpha_composite(img, (x, bh - pad - len(rows)))
            x += img.width + pad
        path = os.path.join(OUT_DIR, f"uebersicht_{g.replace(' ', '_')}.png")
        sheet.resize((bw * 2, bh * 2), Image.NEAREST).save(path)
        print(f"-> {path}")


def cmd_import(path, apply_, name=None):
    name = name or strip_name(path)
    packed = read_packed()
    if name not in packed:
        print(f"Unbekannter Sprite-Name: {name}", file=sys.stderr)
        return 1
    rows = to_ascii(path)
    w, h, _ = packed[name]
    if (len(rows[0]), len(rows)) != (w, h):
        print(f"Hinweis: {name} war {w} x {h}, jetzt {len(rows[0])} x {len(rows)}",
              file=sys.stderr)
    for row in rows:
        print(row)
    if not apply_:
        print("(--apply fehlt, ccm.py unveraendert)", file=sys.stderr)
        return 0
    src = read_ccm()
    data = {n: (pw, ph, rows_of(pw, ph, b))
            for n, (pw, ph, b) in packed.items()}
    data[name] = (len(rows[0]), len(rows), rows)
    new_packed = {n: pk.pack(rows) for n, (_w, _h, rows) in data.items()}
    body = "_PACKED = {\n" + pk.dict_body(new_packed) + "\n}\n"
    i = src.index("_PACKED = {")
    j = src.index("\n}\n", i) + 3
    open(CCM, "w", encoding="utf-8").write(src[:i] + body + src[j:])
    print(f"ccm.py aktualisiert: {name}", file=sys.stderr)
    return 0


def cmd_check():
    packed = read_packed()
    bad = []
    for name, (w, h, blob) in packed.items():
        rows = rows_of(w, h, blob)
        again = pk.pack(rows)
        if again[2] != blob:
            bad.append(name)
    print(f"{len(packed)} Sprites, identisch nach Roundtrip: "
          f"{len(packed) - len(bad)}/{len(packed)} {bad or ''}")
    return 0 if not bad else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--scale" in args:
        scale = int(args[args.index("--scale") + 1])
    else:
        scale = 12
    cmd = args[0] if args else "export"
    if cmd == "export":
        cmd_export(scale)
    elif cmd == "import":
        ziel = args[args.index("--as") + 1] if "--as" in args else None
        sys.exit(cmd_import(args[1], "--apply" in args, ziel))
    elif cmd == "check":
        sys.exit(cmd_check())
    elif cmd == "list":
        cmd_list()
    else:
        print(__doc__)
