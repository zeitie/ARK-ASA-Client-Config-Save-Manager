#!/usr/bin/env python3
"""Sprite-Paletten und 3-Bit-Pixeldaten in ccm.py verwalten.

Format je Sprite: (Breite, Hoehe, RGB-Palette als Hexstring, Base85-Blob).
Index 0 ist transparent. Die Palette enthaelt hoechstens sieben RGB-Farben
fuer die Indizes 1..7. Pixel werden zeilenweise MSB-first mit 3 Bit
gepackt; am Zeilenende wird auf eine volle Byte-Grenze aufgefuellt.
Danach folgt zlib + Base85.

    python3 tools/pack_sprites.py            # Daten im aktuellen Layout pruefen
    python3 tools/pack_sprites.py --apply    # Block im aktuellen Layout schreiben

migrate_entry() liest auch das fruehere Format (1 Byte je Pixel, .GDK) und
uebernimmt dessen drei Farben unveraendert. Der CLI erwartet dagegen den
aktuellen byte-basierten Renderer: Bei einem alten ASCII-Renderer bricht er
vor dem Schreiben mit einem Hinweis ab, statt eine unbrauchbare ccm.py zu
erzeugen.
"""
import ast
import base64
import pathlib
import sys
import zlib

CCM = pathlib.Path(__file__).resolve().parent.parent / "ccm.py"
BITS = 3
MAX_COLORS = 7
CHARS = ".GDK4567"                 # nur fuer lesbare Ausgaben
BASE_COLORS = ((0, 210, 106), (0, 132, 99), (28, 28, 28))
TRANSPARENT = (0, 0, 0, 0)

GROUPS = [
    ("Dinos (je zwei Phasen)", [
        ("BRONTO_SPRITE_1", "Brontosaurus, Phase 1 (schaut nach links)"),
        ("BRONTO_SPRITE_2", "Brontosaurus, Phase 2 (schaut nach links)"),
        ("TREX_SPRITE_1", "T-Rex, Phase 1 (schaut nach links)"),
        ("TREX_SPRITE_2", "T-Rex, Phase 2 (schaut nach links)"),
        ("PTERA_SPRITE_1", "Pteranodon, Phase 1 (schaut nach links)"),
        ("PTERA_SPRITE_2", "Pteranodon, Phase 2 (schaut nach links)"),
        ("TRICERATOPS_SPRITE_1", "Triceratops, Phase 1 (schaut nach links)"),
        ("TRICERATOPS_SPRITE_2", "Triceratops, Phase 2 (schaut nach links)"),
        ("STEGO_SPRITE_1", "Stegosaurus, Phase 1 (schaut nach links)"),
        ("STEGO_SPRITE_2", "Stegosaurus, Phase 2 (schaut nach links)"),
    ]),
    ("Berge (Side-Scroller-Hintergrund, Unterkante = Grundlinie)", [
        ("BERG1_SPRITE", "Bergkette 1"),
        ("BERG2_SPRITE", "Bergkette 2"),
        ("BERG3_SPRITE", "Bergkette 3"),
        ("BERG4_SPRITE", "Felswand"),
    ]),
    ("Baeume 1x (Vordergrund-Reserve, Unterkante = Standlinie)", [
        ("TANNE_GROSS", "Tanne, gross"),
        ("TANNE_KLEIN", "Tanne, klein"),
        ("BAUM_GROSS", "Laubbaum"),
        ("STRAUCH_GROSS", "Strauch, gross"),
        ("STRAUCH_KLEIN", "Strauch, klein"),
        ("GRAS", "Grasbueschel"),
    ]),
    ("Baeume 2x (Mittelgrund)", [
        ("TANNE_GROSS_2X", "Tanne, gross (2x)"),
        ("TANNE_KLEIN_2X", "Tanne, klein (2x)"),
        ("BAUM_GROSS_2X", "Laubbaum (2x)"),
        ("STRAUCH_GROSS_2X", "Strauch, gross (2x)"),
        ("STRAUCH_KLEIN_2X", "Strauch, klein (2x)"),
        ("GRAS_2X", "Grasbueschel (2x)"),
    ]),
]

HEADER = '''# ---------------------------------------------------------
# Sprite-Daten: 3 Bit je Pixel, Index 0 = transparent, 1..7 = RGB-Palette.
# Zeilen werden MSB-first gepackt und auf Byte-Grenzen aufgefuellt;
# danach zlib + Base85. Die Palette ist ein Hexstring aus je 6 Zeichen
# pro Farbe (RRGGBB), beginnend mit Index 1. Gemeinsame Vorlagen:
#   python3 tools/sprites.py export          # PNGs zum Bearbeiten
#   python3 tools/sprites.py import <png> --apply
# RGB-Vorlagen werden beim Import direkt auf hoechstens sieben Shape-
# Farben reduziert; ein ASCII-Zwischenformat ist nicht mehr noetig.
# ---------------------------------------------------------
_PACKED = {
'''

DECODER = '''

class _Sprite(tuple):
    """Bytes-Zeilen mit Palettenindizes und zugehoeriger RGBA-Palette."""

    def __new__(cls, rows, palette):
        self = super().__new__(cls, rows)
        self.palette = palette       # Index 0 ist transparent
        return self


def _sprite(name):
    """3-Bit-Sprite entpacken -> _Sprite mit eigener Farbpalette."""
    w, h, pal, blob = _PACKED[name]
    if w <= 0 or h <= 0:
        raise ValueError(f"Ungueltige Sprite-Groesse: {name}")
    rgb = bytes.fromhex(pal)
    if len(rgb) % 3 or len(rgb) // 3 > 7:
        raise ValueError(f"Ungueltige Sprite-Palette: {name}")
    palette = ((0, 0, 0, 0),) + tuple(
        tuple(rgb[i:i + 3]) + (255,) for i in range(0, len(rgb), 3))

    raw = zlib.decompress(base64.b85decode(blob))
    stride = (w * 3 + 7) // 8
    if len(raw) != h * stride:
        raise ValueError(f"Ungueltige Sprite-Datenlaenge: {name}")
    rows = []
    for y in range(h):
        value = int.from_bytes(raw[y * stride:(y + 1) * stride], "big")
        row = bytes((value >> (stride * 8 - 3 * (x + 1))) & 7
                    for x in range(w))
        if any(v >= len(palette) for v in row):
            raise ValueError(f"Palette zu klein fuer Sprite: {name}")
        rows.append(row)
    return _Sprite(tuple(rows), palette)
'''


def palette_hex(colors):
    """RGB-Farben (Index 1..7) als kompakten Hexstring kodieren."""
    if len(colors) > MAX_COLORS:
        raise ValueError("Hoechstens sieben Farben pro Sprite")
    for color in colors:
        if len(color) != 3 or any(not 0 <= v <= 255 for v in color):
            raise ValueError(f"Ungueltige RGB-Farbe: {color!r}")
    return "".join(f"{r:02x}{g:02x}{b:02x}" for r, g, b in colors)


def parse_palette(text):
    """Hexstring aus palette_hex() in RGB-Tupel umwandeln."""
    if len(text) % 6 or len(text) > MAX_COLORS * 6:
        raise ValueError("Palette muss aus 0..7 RGB-Farben bestehen")
    raw = bytes.fromhex(text)
    return tuple(tuple(raw[i:i + 3]) for i in range(0, len(raw), 3))


def palette_rgba(colors):
    """RGB-Farben ab Index 1 um transparenten Index 0 ergaenzen."""
    return (TRANSPARENT,) + tuple(tuple(c) + (255,) for c in colors)


def merge_palettes(base, override):
    """Nur die klassische Basis-Palette mit Ebenenfarben ueberschreiben."""
    if base != palette_rgba(BASE_COLORS):
        return base
    size = max(len(base), len(override))
    return tuple(override[i] if i < len(override) else
                 base[i] if i < len(base) else TRANSPARENT
                 for i in range(size))


def pack_bits(rows):
    """Palettenindizes zeilenweise in 3 Bit MSB-first packen."""
    out = bytearray()
    for row in rows:
        acc, nbits = 0, 0
        for value in row:
            if not 0 <= value <= 7:
                raise ValueError(f"Palettenindex ausserhalb 0..7: {value}")
            acc = (acc << BITS) | value
            nbits += BITS
            while nbits >= 8:
                nbits -= 8
                out.append((acc >> nbits) & 0xff)
                acc &= (1 << nbits) - 1 if nbits else 0
        if nbits:
            out.append((acc << (8 - nbits)) & 0xff)
    return bytes(out)


def unpack_bits(raw, w, h):
    """3-Bit-Rohdaten in bytes-Zeilen mit Palettenindizes umwandeln."""
    stride = (w * BITS + 7) // 8
    if len(raw) != h * stride:
        raise ValueError("Ungueltige Laenge der 3-Bit-Sprite-Daten")
    rows = []
    for y in range(h):
        value = int.from_bytes(raw[y * stride:(y + 1) * stride], "big")
        rows.append(bytes((value >> (stride * 8 - BITS * (x + 1))) & 7
                          for x in range(w)))
    return tuple(rows)


def pack(rows, colors):
    """Bytes-Zeilen + RGB-Palette -> neuer _PACKED-Eintrag."""
    rows = tuple(bytes(row) for row in rows)
    if not rows or not rows[0]:
        raise ValueError("Sprite darf nicht leer sein")
    w, h = len(rows[0]), len(rows)
    if any(len(row) != w for row in rows):
        raise ValueError("Alle Sprite-Zeilen muessen gleich breit sein")
    if any(v > len(colors) for row in rows for v in row):
        raise ValueError("Palette zu klein fuer verwendete Palettenindizes")
    blob = base64.b85encode(zlib.compress(pack_bits(rows), 9)).decode("ascii")
    return w, h, palette_hex(colors), blob


def unpack(entry):
    """Neuen _PACKED-Eintrag -> (Breite, Hoehe, Bytes-Zeilen, RGB-Farben)."""
    if len(entry) != 4:
        raise ValueError("Erwartet: (Breite, Hoehe, Palette, Blob)")
    w, h, pal, blob = entry
    colors = parse_palette(pal)
    raw = zlib.decompress(base64.b85decode(blob))
    rows = unpack_bits(raw, w, h)
    if any(v > len(colors) for row in rows for v in row):
        raise ValueError("Palette zu klein fuer verwendete Palettenindizes")
    return w, h, rows, colors


def read_packed(src):
    """_PACKED-Dictionary aus Python-Quelltext lesen."""
    i = src.index("_PACKED = {")
    j = src.index("\n}\n", i) + 3
    return ast.literal_eval(src[src.index("=", i) + 1:j])


def wrap(blob, width=72):
    return "\n".join(f'            "{blob[i:i + width]}"'
                     for i in range(0, len(blob), width))


def dict_body(sprites):
    """Eintraege des packed-Dicts ohne Rahmen formatieren."""
    out = []
    for name, (w, h, pal, blob) in sprites.items():
        out.append(f'    "{name}": ({w}, {h}, "{pal}",\n{wrap(blob)}),')
    return "\n".join(out)


def replace_packed(src, sprites):
    """Nur den _PACKED-Block im Quelltext ersetzen."""
    i = src.index("_PACKED = {")
    j = src.index("\n}\n", i) + 3
    block = "_PACKED = {\n" + dict_body(sprites) + "\n}\n"
    return src[:i] + block + src[j:]


def runtime_block(sprites):
    return (HEADER + dict_body(sprites) + "\n}\n" + DECODER).lstrip("\n")


def migrate_entry(entry):
    """Altes 1-Byte- oder aktuelles 3-Bit-Format -> neuer Eintrag."""
    if len(entry) == 4:
        _w, _h, rows, colors = unpack(entry)
        return pack(rows, colors)
    if len(entry) != 3:
        raise ValueError("Unbekanntes Sprite-Format")
    w, h, blob = entry
    raw = zlib.decompress(base64.b85decode(blob))
    if len(raw) != w * h:
        raise ValueError("Ungueltige Laenge der alten Sprite-Daten")
    rows = tuple(raw[y * w:(y + 1) * w] for y in range(h))
    return pack(rows, BASE_COLORS)


def apply(src):
    """Sprite-Block und Decoder migrieren, Zuweisungen unveraendert lassen."""
    old = read_packed(src)
    sprites = {name: migrate_entry(entry) for name, entry in old.items()}
    start_mark = "# ---------------------------------------------------------\n# Sprite-Daten"
    end_mark = ("\n\n# ---------------------------------------------------------\n"
                "# Dino-Sprites")
    if start_mark not in src or end_mark not in src:
        raise ValueError("Sprite-Block-Marker in ccm.py nicht gefunden")
    start = src.index(start_mark)
    end = src.index(end_mark, start)
    new = src[:start] + runtime_block(sprites) + src[end:]
    if "def _palette_for" not in new or "def _flip_sprite" not in new:
        raise ValueError(
            "ccm.py verwendet noch den alten ASCII-Renderer. Der CLI migriert "
            "nur Daten im aktuellen Byte-Renderer-Layout und hat nichts "
            "geschrieben; Renderer und Sprite-Block muessen zusammen passen.")
    raw = sum(w * h for w, h, _pal, _blob in sprites.values())
    packed = sum(len(blob) for _w, _h, _pal, blob in sprites.values())
    return new, raw, packed


if __name__ == "__main__":
    source = CCM.read_text(encoding="utf-8")
    updated, pixels, encoded = apply(source)
    count = len(read_packed(source))
    print(f"{count} Sprites, {pixels} Pixel, 3 Bit + Shape-Paletten; "
          f"Base85: {encoded} Zeichen", file=sys.stderr)
    if "--apply" in sys.argv:
        CCM.write_text(updated, encoding="utf-8")
        print("ccm.py geschrieben", file=sys.stderr)
    else:
        print("Nur Vorschau; mit --apply wird ccm.py geschrieben",
              file=sys.stderr)
