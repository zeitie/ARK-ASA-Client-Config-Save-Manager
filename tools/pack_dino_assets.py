#!/usr/bin/env python3
"""Packt die extrahierten Dino-Assets als 3-Bit-Sprites in ccm.py.

Liest die 4-Bit-PNGs aus assets/extracted/ (Farbtyp 3, Palette: Index 0
transparent + max. 7 Farben), wandelt sie in _PACKED-Eintraege und
ersetzt die Dino-Sprite-Zuweisungen in ccm.py:

    python3 tools/pack_dino_assets.py           # nur pruefen (Dry-Run)
    python3 tools/pack_dino_assets.py --apply   # ccm.py schreiben

Die Wasserdinos (Plesiosaurier, Mosasaurus) werden nicht gepackt - die
Header-Animation hat keine Wasserlinie.
"""
import os
import re
import struct
import sys
import zlib

import pack_sprites

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CCM = os.path.join(ROOT, "ccm.py")
SRC_DIR = os.path.join(ROOT, "assets", "extracted")

# Asset -> Sprite-Name + Blickrichtung der Zeichnung
DINOS = [
    ("dino_spinosaurus.png", "SPINO_SPRITE", "left"),
    ("dino_raptor.png", "RAPTOR_SPRITE", "right"),
    ("dino_pachyrhino.png", "PACHYRHINO_SPRITE", "left"),
    ("dino_stegosaurus.png", "STEGO_SPRITE", "left"),
    ("dino_carbonemys.png", "CARBONEMYS_SPRITE", "left"),
    ("dino_dimetrodon.png", "DIMETRODON_SPRITE", "left"),
    ("dino_iguanodon.png", "IGUANODON_SPRITE", "right"),
    ("dino_brontosaurus.png", "BRONTOSAURUS_SPRITE", "right"),
    ("dino_mammut.png", "MAMMUT_SPRITE", "left"),
    ("dino_pteranodon.png", "PTERA_SPRITE", "left"),
]

OLD_DINO_SPRITES = {
    "BRONTO_SPRITE_1", "BRONTO_SPRITE_2", "TREX_SPRITE_1", "TREX_SPRITE_2",
    "PTERA_SPRITE_1", "PTERA_SPRITE_2", "TRICERATOPS_SPRITE_1",
    "TRICERATOPS_SPRITE_2", "STEGO_SPRITE_1", "STEGO_SPRITE_2",
    "TREX_SPRITE", "SPINO_SPRITE",
}


def load_png4(path):
    """4-Bit-Index-PNG -> (Indizes-Zeilen als bytes, RGB-Palette 1..7)."""
    data = open(path, "rb").read()
    pos, w, h, idat = 8, None, None, bytearray()
    plte = trns = None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ct = struct.unpack(">IIBB", body[:10])
            if depth != 4 or ct != 3:
                raise ValueError(f"Erwartet 4-Bit-Index-PNG: {path}")
        elif tag == b"IDAT":
            idat += body
        elif tag == b"PLTE":
            plte = body
        elif tag == b"tRNS":
            trns = body
        pos += 12 + ln
    n = len(plte) // 3
    alphas = [trns[i] if trns and i < len(trns) else 255 for i in range(n)]
    colors = [tuple(plte[i * 3:i * 3 + 3]) for i in range(1, n)]
    raw = zlib.decompress(bytes(idat))
    stride = (w + 1) // 2 + 1
    rows = []
    for y in range(h):
        row = raw[y * stride + 1:(y + 1) * stride]
        line = bytearray(w)
        for xb in range((w + 1) // 2):
            hi = row[xb] >> 4
            lo = row[xb] & 15
            if xb * 2 < w and alphas[hi]:
                line[xb * 2] = hi
            if xb * 2 + 1 < w and alphas[lo]:
                line[xb * 2 + 1] = lo
        rows.append(bytes(line))
    return rows, colors


def main():
    apply = "--apply" in sys.argv
    src = open(CCM, encoding="utf-8").read()
    packed = pack_sprites.read_packed(src)

    # Alte Dinos raus (gehören nicht mehr in die Animation)
    kept = {name: entry for name, entry in packed.items()
            if name not in OLD_DINO_SPRITES}

    # Neue Dinos aus den extrahierten 4-Bit-PNGs
    new = {}
    for file, name, _faces in DINOS:
        rows, colors = load_png4(os.path.join(SRC_DIR, file))
        new[name] = pack_sprites.pack(rows, colors)
        print(f"{name}: {new[name][0]}x{new[name][1]}, "
              f"{len(new[name][2]) // 6} Farben")

    combined = dict(sorted({**kept, **new}.items()))
    out = pack_sprites.replace_packed(src, combined)

    # Sprite-Zuweisungen: alle Dino-Zeilen (alte oder vorige Generation)
    # durch die aktuellen ersetzen
    lines = out.split("\n")
    dino_names = {name for _f, name, _faces in DINOS}
    new_assign = {
        "SPINO_SPRITE": "Spinosaurus, schaut nach links",
        "RAPTOR_SPRITE": "Raptor, schaut nach rechts",
        "PACHYRHINO_SPRITE": "Pachyrhinosaurus, schaut nach links",
        "STEGO_SPRITE": "Stegosaurus, schaut nach links",
        "CARBONEMYS_SPRITE": "Carbonemys, schaut nach links",
        "DIMETRODON_SPRITE": "Dimetrodon, schaut nach links",
        "IGUANODON_SPRITE": "Iguanodon, schaut nach rechts",
        "BRONTOSAURUS_SPRITE": "Brontosaurus, schaut nach rechts",
        "MAMMUT_SPRITE": "Mammut, schaut nach links",
        "PTERA_SPRITE": "Pteranodon, schaut nach links",
    }
    out_lines = []
    replaced = False
    for line in lines:
        m = re.match(r'^\s*([A-Z_0-9]+)\s*=\s*_sprite\("([A-Z_0-9]+)"\)', line)
        if m and (m.group(1) in dino_names or m.group(2) in OLD_DINO_SPRITES):
            if not replaced:
                for name, comment in new_assign.items():
                    out_lines.append(f'{name} = _sprite("{name}")   # {comment}')
                replaced = True
            continue
        out_lines.append(line)
    if not replaced:
        raise ValueError("Keine Dino-Sprite-Zeilen in ccm.py gefunden")
    out = "\n".join(out_lines)

    if apply:
        open(CCM, "w", encoding="utf-8").write(out)
        print("ccm.py aktualisiert")
    else:
        import ast
        ast.parse(out)
        print("Dry-Run ok (ohne --apply wird nichts geschrieben)")


if __name__ == "__main__":
    sys.exit(main())
