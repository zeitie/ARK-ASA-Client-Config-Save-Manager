#!/usr/bin/env python3
"""Sprite-ASCII aus ccm.py einsammeln und als gepackten Block zurueckschreiben.

Format: 1 Byte je Pixel (0 = leer, 1 = G, 2 = D, 3 = K), zlib-gepackt und
Base85-kodiert (b85 enthaelt keine Anfuehrungszeichen/Backslashes).

    python3 tmp/pack_sprites.py            # Vorschau: Groesse + Block
    python3 tmp/pack_sprites.py --apply    # ccm.py umbauen
"""
import ast
import base64
import pathlib
import re
import sys
import zlib

CCM = pathlib.Path(__file__).resolve().parent.parent / "ccm.py"
CHARS = ".GDK"

GROUPS = [
    ("Dinos (48 x 36, je zwei Phasen)", [
        ("BRONTO_SPRITE_1", "Brontosaurus, Phase 1 (schaut nach links)"),
        ("BRONTO_SPRITE_2", "Brontosaurus, Phase 2 (schaut nach links)"),
        ("TREX_SPRITE_1", "T-Rex, Phase 1 (schaut nach links)"),
        ("TREX_SPRITE_2", "T-Rex, Phase 2 (schaut nach links)"),
        ("PTERA_SPRITE_1", "Pteranodon, Phase 1 (schaut nach rechts)"),
        ("PTERA_SPRITE_2", "Pteranodon, Phase 2 (schaut nach rechts)"),
        ("TRICERATOPS_SPRITE_1", "Triceratops, Phase 1 (schaut nach links), "
         "54 x 38"),
        ("TRICERATOPS_SPRITE_2", "Triceratops, Phase 2 (schaut nach links), "
         "54 x 38"),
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
# Sprite-Daten (gepackt): 1 Byte je Pixel, 0 = leer, 1 = G,
# 2 = D, 3 = K; zlib-gepackt + Base85.  Gemeinsame Vorlagen:
#   python3 tools/sprites.py export          # PNGs zum Bearbeiten
#   python3 tools/sprites.py import <png> --apply
# Bildpunkte/Formen werden also nicht mehr als ASCII im Quelltext
# gehalten, sondern hier gepackt und erst zur Laufzeit entpackt.
# ---------------------------------------------------------
_SPRITE_CHARS = ".GDK"
_PACKED = {
'''


def collect(src):
    """Alle Sprite-Konstanten aus dem Quelltext lesen (ASCII- oder Packformat)."""
    found = {}
    for _, names in GROUPS:
        for name, _ in names:
            m = re.search(rf"^{name} = \([^\n]*\n((?:\s+\"[.GDK]+\",\n)+)\)$",
                          src, re.M)
            if m:
                found[name] = re.findall(r'"([.GDK]+)"', m.group(1))
    return found


def pack(rows):
    w, h = len(rows[0]), len(rows)
    raw = bytes(CHARS.index(ch) for row in rows for ch in row)
    blob = base64.b85encode(zlib.compress(raw, 9)).decode("ascii")
    return w, h, blob


def wrap(blob, width=72):
    return "\n".join(f'            "{blob[i:i + width]}"'
                     for i in range(0, len(blob), width))


def dict_body(sprites):
    """Nur die Eintraege des packed-Dicts (ohne Rahmen)."""
    out = []
    for _, names in GROUPS:
        for name, _c in names:
            w, h, blob = sprites[name]
            out.append(f'    "{name}": ({w}, {h},\n{wrap(blob)}),')
    return "\n".join(out)


def dict_block(sprites):
    out = [HEADER, dict_body(sprites), "}\n"]
    out.append('''

def _sprite(name):
    """Gepacktes Sprite entpacken -> Zeilen mit G/D/K/.' (Laufzeitform)."""
    w, h, blob = _PACKED[name]
    raw = zlib.decompress(base64.b85decode(blob))
    return tuple("".join(_SPRITE_CHARS[v] for v in raw[y * w:(y + 1) * w])
                 for y in range(h))
''')
    return "\n".join(out)


def assign_block(sprites, comment, names, extra=""):
    out = ["# " + "-" * 57, "# " + comment, "# " + "-" * 57]
    for name, note in names:
        out.append(f'{name} = _sprite("{name}")'
                   f'{"" if not note else "   # " + note}')
    return "\n".join(out) + "\n" + extra


def apply(src):
    """ASCII-Bloecke durch den gepackten Block + Zuweisungen ersetzen."""
    rows_by_name = collect(src)
    if len(rows_by_name) < sum(len(g) for _, g in GROUPS):
        # teilweise schon gepackt: fehlende Eintraege aus _PACKED holen
        i = src.index("_PACKED = {")
        j = src.index("\n}\n", i) + 3
        packed = ast.literal_eval(src[src.index("=", i) + 1:j])
        for name, (w, h, blob) in packed.items():
            if name in rows_by_name:
                continue
            raw = zlib.decompress(base64.b85decode(blob))
            rows_by_name[name] = ["".join(CHARS[v] for v in raw[y * w:(y + 1) * w])
                                  for y in range(h)]
    sprites = {name: pack(rows) for name, rows in rows_by_name.items()}

    def region(text, a_mark, b_mark, new_text, keep_b=True):
        """Ersetzen, falls die Marker vorhanden sind (sonst unveraendert)."""
        if a_mark not in text or b_mark not in text:
            return text
        a = text.index(a_mark)
        b = text.index(b_mark, a)
        return text[:a] + new_text + text[b if keep_b else b:]

    # 1) Dino-Sprites -> gepackter Block + Zuweisungen
    new = (dict_block(sprites) + "\n\n" +
           assign_block(sprites, "Dino-Sprites fuer die Kopfzeilen-Animation, "
                        "je zwei Phasen (48 x 36),\n# Vorlagen: "
                        "tmp/sprites_png/", GROUPS[0][1]))
    src = region(src, "# ---------------------------------------------------------\n"
                 "# Dino-Sprites fuer die Kopfzeilen-Animation",
                 "\n\nDINO_COLORS = {", new)

    # 2) Berge
    src = region(src, "# ---------------------------------------------------------\n"
                 "# Side-Scroller-Hintergrund", "\nBERG_PANORAMA = (BERG1_SPRITE",
                 assign_block(sprites, "Side-Scroller-Hintergrund: Berge "
                              "(Unterkante = Grundlinie)", GROUPS[1][1]))

    # 3) Baeume 1x + 2x
    trees = (assign_block(sprites, "Baeume 1x (Reserve fuer einen Vordergrund, "
                          "Unterkante = Standlinie)", GROUPS[2][1]) + "\n" +
             assign_block(sprites, "Baeume 2x (Mittelgrund, eigene Entwuerfe)",
                          GROUPS[3][1]))
    src = region(src, "# ---------------------------------------------------------\n"
                 "# Mittelgrund: einfache Baeume", "\nTREE_BAND_W = ", trees)
    return src, sum(w * h for w, h, _ in sprites.values()), \
        sum(len(b) for _, _, b in sprites.values())


if __name__ == "__main__":
    src = CCM.read_text(encoding="utf-8")
    new, raw, packed = apply(src)
    print(f"{len(GROUPS and [n for _, g in GROUPS for n, _ in g])} Sprites, "
          f"{raw} Pixel -> {packed} Zeichen Base85 "
          f"({100 * packed / max(1, raw):.0f} %)", file=sys.stderr)
    if "--apply" in sys.argv:
        CCM.write_text(new, encoding="utf-8")
        print("ccm.py geschrieben", file=sys.stderr)
    else:
        print(new[:1000])
