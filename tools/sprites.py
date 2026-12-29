#!/usr/bin/env python3
"""Sprites mit eigenen 3-Bit-Paletten als PNG exportieren und importieren.

Die Bilddaten liegen in ccm.py als 3 Bit je Pixel vor: Index 0 ist
transparent, die Indizes 1..7 verweisen auf die RGB-Palette des jeweiligen
Shapes. Zeilen werden MSB-first gepackt, auf Bytes aufgefuellt und anschliessend
mit zlib + Base85 kodiert.

    python3 tools/sprites.py export [--scale 12]
        tmp/sprites_png/<NAME>.png          transparent, 1 Pixel = <scale> px
        tmp/sprites_png/<NAME>_1x.png       1 Pixel = 1 px
        tmp/sprites_png/<NAME>_dunkel.png   Vorschau in App-Farben auf BG
        tmp/sprites_png/uebersicht_<gruppe>.png

    python3 tools/sprites.py import <datei.png> [--as NAME] [--scale N] [--apply]
        liest RGB/RGBA direkt, bestimmt hoechstens sieben Shape-Farben und
        ersetzt mit --apply den Eintrag in ccm.py. --as NAME waehlt das
        Ziel-Sprite, wenn der Dateiname nicht dem Konstantennamen entspricht
        (z. B. BRONTOSAURUS_SPRITE_1.5x_1.png -> BRONTO_SPRITE_1).

    python3 tools/sprites.py check       # Roundtrip aller Sprites pruefen
    python3 tools/sprites.py list        # Namen, Masse, Farben und Blobgroesse

Bei mehr als sieben RGB-Farben erzeugt Pillow eine Median-Cut-Palette.
Die endgueltige Zuordnung erfolgt mit der naechsten Farbe im CIELAB-Farbraum;
Ditherung und das fruehere RGB -> .GDK-Zwischenformat entfallen. Alphawerte
unter 128 gelten als transparent, alle gespeicherten Palettenfarben sind opak.
Zum Bearbeiten sind die transparenten Normal-PNGs vorgesehen. In opaken
Dunkel-Vorschauen ist eingeschlossener Hintergrund nicht von einer gleich-
farbigen Shape-Fuellung unterscheidbar; entfernt wird nur randverbundener
Hintergrund per Flood Fill.
"""
import os
import re
import sys
from collections import Counter, deque
from functools import lru_cache
from math import gcd

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack_sprites as pk                                    # noqa: E402

CCM = pk.CCM
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "tmp", "sprites_png")
BG = (20, 26, 23)
BASE = ((0, 0, 0, 0), (0, 210, 106, 255), (0, 132, 99, 255),
        (28, 28, 28, 255))
BASE_RGB = tuple(color[:3] for color in BASE[1:])
CHARS = pk.CHARS                     # nur fuer die Textausgabe

# Optionale Anzeige-Overrides wie in ccm.py. Sie gelten nur fuer Shapes mit
# der klassischen Basis-Palette; eigene abweichende Paletten bleiben erhalten.
PALETTES = {
    "Dinos": BASE,
    "Berge": ((0, 0, 0, 0), (0, 118, 60, 255), (0, 74, 56, 255),
              (14, 20, 18, 255)),
    "Baeume 1x": ((0, 0, 0, 0), (0, 172, 88, 255), (0, 106, 78, 255),
                  (22, 28, 26, 255)),
    "Baeume 2x": ((0, 0, 0, 0), (0, 172, 88, 255), (0, 106, 78, 255),
                  (22, 28, 26, 255)),
}


# -- ccm.py lesen/schreiben -------------------------------------------
def read_ccm():
    return CCM.read_text(encoding="utf-8")


def read_packed(src=None):
    return pk.read_packed(src or read_ccm())


def group_of(name):
    for title, names in pk.GROUPS:
        if name in [n for n, _ in names]:
            return title.split(" (")[0]
    return "?"


# -- PNG <-> Palettenindizes ------------------------------------------
def to_image(rows, scale, palette, background=None):
    """Bytes-Zeilen + RGBA-Palette -> Pillow-Bild."""
    w, h = len(rows[0]), len(rows)
    img = Image.new("RGBA", (w * scale, h * scale),
                    background if background else (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, index in enumerate(row):
            if index >= len(palette) or palette[index][3] == 0:
                continue
            color = palette[index]
            for dy in range(scale):
                for dx in range(scale):
                    px[x * scale + dx, y * scale + dy] = color
    return img


def cell_size(img):
    """Zellgroesse aus horizontalen Farblaeufen schaetzen."""
    w, h = img.size
    px = img.load()
    divisor = 0
    for y in range(h):
        run = 1
        for x in range(1, w):
            if px[x, y] == px[x - 1, y]:
                run += 1
            else:
                divisor = gcd(divisor, run)
                run = 1
        divisor = gcd(divisor, run)
    return max(1, divisor)


@lru_cache(maxsize=None)
def _lab(color):
    """sRGB -> CIELAB (D65), fuer farbmetrisch nahe Palettenzuordnung."""
    linear = []
    for value in color:
        value = value / 255.0
        linear.append(((value + 0.055) / 1.055) ** 2.4
                      if value > 0.04045 else value / 12.92)
    r, g, b = linear
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883

    def f(value):
        return (value ** (1 / 3) if value > 0.008856
                else 7.787 * value + 16 / 116)

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _nearest(color, candidates):
    lab = _lab(color)
    return min(candidates, key=lambda candidate: (
        sum((a - b) ** 2 for a, b in zip(lab, _lab(candidate))), candidate))


def _median_cut(colors):
    """Hoechstens sieben repraesentative RGB-Farben mit Pillow bestimmen."""
    strip = Image.new("RGB", (len(colors), 1))
    strip.putdata(colors)
    quantize = getattr(Image, "Quantize", Image)
    dither = getattr(Image, "Dither", Image)
    reduced = strip.quantize(colors=pk.MAX_COLORS,
                             method=quantize.MEDIANCUT,
                             dither=dither.NONE)
    palette = reduced.getpalette()
    used = sorted(set(reduced.tobytes()))
    return tuple(tuple(palette[i * 3:i * 3 + 3]) for i in used)


def _border_background(px, w, h, corners):
    """Maske des einfarbigen Hintergrunds, der mit dem Bildrand verbunden ist."""
    border = ([px[x, 0] for x in range(w)] +
              [px[x, h - 1] for x in range(w)] +
              [px[0, y] for y in range(h)] +
              [px[w - 1, y] for y in range(h)])
    # Dunkel-Vorschauen verwenden BG exakt. Diese Erkennung funktioniert
    # auch dann, wenn ein Shape eine oder mehrere Ecken berührt. Exaktheit
    # verhindert, dass aehnliche dunkle Konturfarben mit entfernt werden.
    if any(c[3] >= 128 and c[:3] == BG for c in border):
        first, tolerance = BG, 0
    elif all(c[3] >= 128 for c in corners):
        first = corners[0][:3]
        if not all(all(abs(c[i] - first[i]) <= 12 for i in range(3))
                   for c in corners[1:]):
            return None
        tolerance = 12
    else:
        return None

    def matches(x, y):
        color = px[x, y]
        return (color[3] >= 128 and
                all(abs(color[i] - first[i]) <= tolerance for i in range(3)))

    mask = bytearray(w * h)
    queue = deque()

    def add(x, y):
        pos = y * w + x
        if not mask[pos] and matches(x, y):
            mask[pos] = 1
            queue.append((x, y))

    for x in range(w):
        add(x, 0)
        add(x, h - 1)
    for y in range(h):
        add(0, y)
        add(w - 1, y)
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                add(nx, ny)
    return mask


def to_indexed(path, scale=0):
    """RGB/RGBA-PNG direkt -> (Bytes-Zeilen, RGB-Palette mit max. 7 Farben)."""
    with Image.open(path) as source:
        img = source.convert("RGBA")
    w, h = img.size
    px = img.load()
    if not scale:
        scale = cell_size(img) if w > 40 else 1
    if scale <= 0 or w % scale or h % scale:
        raise ValueError(f"Bildmass {w} x {h} ist nicht durch Zellgroesse "
                         f"{scale} teilbar")
    gw, gh = w // scale, h // scale

    # Nur einen einfarbigen Hintergrund entfernen, der tatsaechlich mit dem
    # Bildrand verbunden ist. Gleichfarbige eingeschlossene Shape-Flaechen
    # bleiben so erhalten (Flood Fill statt globaler Farbfilterung).
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    # Vorhandene Alpha-Transparenz hat Vorrang vor jeder Farberkennung.
    has_transparency = img.getchannel("A").getextrema()[0] < 128
    background = (None if has_transparency else
                  _border_background(px, w, h, corners))
    cells = []
    for gy in range(gh):
        for gx in range(gw):
            pixels = []
            for dy in range(scale):
                for dx in range(scale):
                    r, g, b, a = px[gx * scale + dx, gy * scale + dy]
                    if a < 128:
                        continue
                    if (background is not None and
                            background[(gy * scale + dy) * w +
                                       gx * scale + dx]):
                        continue
                    pixels.append((r, g, b))
            if len(pixels) < scale * scale / 2:
                cells.append(None)
            else:
                # Bei skalierter Pixelart zaehlt die haeufigste Zellfarbe.
                cells.append(Counter(pixels).most_common(1)[0][0])

    color_counts = Counter(color for color in cells if color is not None)
    if not color_counts:
        return tuple(bytes(gw) for _ in range(gh)), ()

    unique = tuple(color_counts)
    opaque = [color for color in cells if color is not None]
    candidates = unique if len(unique) <= pk.MAX_COLORS else _median_cut(opaque)
    assigned = {color: _nearest(color, candidates) for color in unique}

    assigned_counts = Counter()
    for color, count in color_counts.items():
        assigned_counts[assigned[color]] += count
    ordered = sorted(assigned_counts, key=lambda color: (-assigned_counts[color],
                                                         color))
    # Bei klassischen Vorlagen bleiben G/D/K auf den Indizes 1..3. Reine
    # Basis-Shapes werden so weiterhin von Ebenen-Overrides erfasst.
    if len(unique) <= pk.MAX_COLORS and all(c in color_counts for c in BASE_RGB):
        ordered = list(BASE_RGB) + [c for c in ordered if c not in BASE_RGB]
    colors = tuple(ordered)
    indices = {color: i + 1 for i, color in enumerate(colors)}

    rows = []
    for y in range(gh):
        row = []
        for x in range(gw):
            color = cells[y * gw + x]
            row.append(0 if color is None else indices[assigned[color]])
        rows.append(bytes(row))
    return tuple(rows), colors


def format_rows(rows):
    """Nur fuer die Kontrollausgabe: Indizes als .GDK4567 darstellen."""
    return ["".join(CHARS[value] for value in row) for row in rows]


def strip_name(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem.startswith("uebersicht"):
        return None
    return re.split(r"_(?:1x|dunkel)$", stem)[0]


# -- Befehle ----------------------------------------------------------
def cmd_list():
    packed = read_packed()
    for name, entry in packed.items():
        w, h, rows, colors = pk.unpack(entry)
        print(f"{name:22s} {w:3d} x {h:3d}  {len(colors)} Farben  "
              f"{len(entry[3]):5d} Base85-Zeichen  ({group_of(name)})")
    print(f"{len(packed)} Sprites")


def cmd_export(scale):
    os.makedirs(OUT_DIR, exist_ok=True)
    packed = read_packed()
    groups = {}
    for name, entry in packed.items():
        w, h, rows, colors = pk.unpack(entry)
        own = pk.palette_rgba(colors)
        group = group_of(name)
        display = pk.merge_palettes(own, PALETTES.get(group, BASE))
        to_image(rows, scale, own).save(os.path.join(OUT_DIR, f"{name}.png"))
        to_image(rows, 1, own).save(os.path.join(OUT_DIR, f"{name}_1x.png"))
        to_image(rows, scale, display, BG + (255,)).save(
            os.path.join(OUT_DIR, f"{name}_dunkel.png"))
        groups.setdefault(group, []).append((rows, display))
        print(f"{name}: {w} x {h} Pixel, {len(colors)} Farben")
    for group, sprites in groups.items():
        pad = 8
        width = sum(len(rows[0]) + pad for rows, _pal in sprites) + pad
        height = max(len(rows) for rows, _pal in sprites) + 2 * pad
        sheet = Image.new("RGBA", (width, height), BG + (255,))
        x = pad
        for rows, palette in sprites:
            img = to_image(rows, 1, palette, BG + (255,))
            sheet.alpha_composite(img, (x, height - pad - len(rows)))
            x += img.width + pad
        path = os.path.join(OUT_DIR, f"uebersicht_{group.replace(' ', '_')}.png")
        resampling = getattr(Image, "Resampling", Image)
        sheet.resize((width * 2, height * 2), resampling.NEAREST).save(path)
        print(f"-> {path}")


def cmd_import(path, apply_, name=None, scale=0):
    name = name or strip_name(path)
    packed = read_packed()
    if name not in packed:
        print(f"Unbekannter Sprite-Name: {name}", file=sys.stderr)
        return 1
    rows, colors = to_indexed(path, scale=scale)
    w, h = len(rows[0]), len(rows)
    old_w, old_h = packed[name][:2]
    if (w, h) != (old_w, old_h):
        print(f"Hinweis: {name} war {old_w} x {old_h}, jetzt {w} x {h}",
              file=sys.stderr)
    print(f"Palette ({len(colors)} Farben): " + " ".join(
        "#" + pk.palette_hex((color,)) for color in colors))
    for row in format_rows(rows):
        print(row)
    if not apply_:
        print("(--apply fehlt, ccm.py unveraendert)", file=sys.stderr)
        return 0
    new_packed = dict(packed)
    new_packed[name] = pk.pack(rows, colors)
    src = pk.replace_packed(read_ccm(), new_packed)
    CCM.write_text(src, encoding="utf-8")
    print(f"ccm.py aktualisiert: {name}", file=sys.stderr)
    return 0


def cmd_check():
    packed = read_packed()
    bad = []
    for name, entry in packed.items():
        _w, _h, rows, colors = pk.unpack(entry)
        if pk.pack(rows, colors) != entry:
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
        target = args[args.index("--as") + 1] if "--as" in args else None
        import_scale = int(args[args.index("--scale") + 1]) \
            if "--scale" in args else 0
        sys.exit(cmd_import(args[1], "--apply" in args, target, import_scale))
    elif cmd == "check":
        sys.exit(cmd_check())
    elif cmd == "list":
        cmd_list()
    else:
        print(__doc__)
