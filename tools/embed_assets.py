#!/usr/bin/env python3
"""Bettet die Hintergrund-Grafiken als base85-PNG in ccm.py ein.

Die ccm.py ist dadurch allein lauffaehig (keine externen Grafikdateien
noetig).  Die PNG-Daten werden unveraendert (verlustfrei) zwischen den
Markern `# === ASSET_PNG ...` in ccm.py abgelegt; der Block wird bei
jedem Lauf neu geschrieben, geaenderte Kacheln landen also automatisch
in der naechsten Version.

Aufruf:  python3 tools/embed_assets.py
"""
import base64
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CCM = os.path.join(ROOT, "ccm.py")

# (Datei in assets/, Header-Kommentar)
FILES = [
    ("landschaft_endlos.png", "Landschaftspanorama (Berge, Grasband)"),
    ("baum_kachel.png", "Baumreihen-Kachel (9 Baeume)"),
    ("hintergrund_kachel.png", "Fernbegruenungs-Kachel"),
    ("vordergrund_kachel.png", "Vordergrund-Kachel (Pflanzen/Felsen)"),
]

BEGIN = "# === ASSET_PNG (automatisch erzeugt: tools/embed_assets.py) ==="
END = "# === ASSET_PNG ENDE ==="


def build_block():
    out = [BEGIN, "ASSET_PNG = {"]
    for name, comment in FILES:
        with open(os.path.join(ROOT, "assets", name), "rb") as fh:
            data = fh.read()
        b85 = base64.b85encode(data).decode("ascii")
        out.append(f'    # {comment}')
        out.append(f'    "{name[:-4]}": (')
        for i in range(0, len(b85), 96):
            out.append(f'        "{b85[i:i + 96]}"')
        out.append("    ),")
    out.append("}")
    out.append(END)
    return "\n".join(out)


def main():
    with open(CCM, "r", encoding="utf-8") as fh:
        src = fh.read()
    if BEGIN not in src or END not in src:
        raise SystemExit("Marker-Region '# === ASSET_PNG ...' nicht gefunden")
    block = build_block()
    neu = re.sub(
        r"# === ASSET_PNG \(automatisch erzeugt: tools/embed_assets\.py\) ===\n"
        r".*?# === ASSET_PNG ENDE ===",
        lambda _m: block, src, flags=re.S)
    if neu != src:
        with open(CCM, "w", encoding="utf-8") as fh:
            fh.write(neu)
    kb = len(block) // 1024
    print(f"ASSET_PNG {'aktualisiert' if neu != src else 'unverändert'} ({kb} KB Quelltext)")


if __name__ == "__main__":
    main()
