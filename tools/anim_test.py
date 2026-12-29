#!/usr/bin/env python3
"""Teststand für die Kopfzeilen-Animation aus ccm.py.

Zeigt die komplette Header-Szene (Bergpanorama, hintere/mittlere/vordere
Vegetation, Grundlinie, Dinos, Vordergrundflora) mit den NEUEN Dino-Shapes
aus assets/dinos/*_[12].png und erlaubt per Drehregler:

  * Bewegungsgeschwindigkeit jedes Dinos (Tempo)
  * Animationsgeschwindigkeit jedes Dinos (Phasenwechsel)
  * Laufgeschwindigkeit jeder Hintergrund-Ebene

Aus den Reglerstellungen (Faktor ≠ 1.00) ermittelt der Button
„Korrekturwerte für ccm.py …“ die resultierenden Absolutwerte, die dann
in ccm.py eingetragen werden (DINO_RUNNERS bzw. *_SPEED-Konstanten).

Nur Python-Stdlib.  Sprites, Vegetationsbänder und Basisgeschwindigkeiten
werden per AST-Extraktion direkt aus ccm.py übernommen, damit der
Teststand immer genau das zeigt, was die App zeigt.
"""

import ast
import base64
import json
import random
import struct
import tkinter as tk
import zlib
from datetime import datetime
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "dinos"
CCM_PY = ROOT / "ccm.py"

DISPLAY_NAMES = {
    "BRONTO": "Brontosaurus",
    "TRICERATOPS": "Triceratops",
    "STEGO": "Stegosaurus",
    "TREX": "T-Rex",
    "PTERA": "Pteranodon",
}


# ---------------------------------------------------------
# Mechanik + Sprites aus ccm.py übernehmen (ohne die App zu starten)
# ---------------------------------------------------------
def _load_ccm_anim():
    """Sprite-/Band-Definitionen aus ccm.py extrahieren und ausführen."""
    src = CCM_PY.read_text(encoding="utf-8")
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)

    def node_lines(node):
        return "".join(lines[node.lineno - 1:node.end_lineno])

    segment = png_pixels_src = color_assign = None
    runner_cls = None
    scene_attrs = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "_PACKED":
                    segment = node
                if isinstance(target, ast.Tuple) and any(
                        isinstance(n, ast.Name) and n.id == "BG"
                        for n in target.elts):
                    color_assign = node
        elif isinstance(node, ast.FunctionDef) and node.name == "_png_pixels":
            png_pixels_src = node_lines(node)
        elif isinstance(node, ast.ClassDef) and node.name == "_DinoRunner":
            runner_cls = node
        elif isinstance(node, ast.ClassDef) and node.name == "_DinoScene":
            for sub in node.body:
                if isinstance(sub, ast.Assign) and len(sub.targets) == 1 \
                        and isinstance(sub.targets[0], ast.Name):
                    try:
                        scene_attrs[sub.targets[0].id] = \
                            ast.literal_eval(sub.value)
                    except ValueError:
                        pass

    if segment is None or png_pixels_src is None or runner_cls is None:
        raise RuntimeError("Sprite-Abschnitt in ccm.py nicht gefunden")

    # Von der _PACKED-Zuweisung bis vor _DinoRunner: enthaelt _sprite,
    # Farbreiter, Dino-/Berg-/Baum-Sprites und die Band-Zusammenstellung.
    code = (png_pixels_src + "\n"
            + "".join(lines[segment.lineno - 1:runner_cls.lineno - 1]))
    ns = {"zlib": zlib, "base64": base64, "struct": struct, "random": random}
    exec(compile(code, str(CCM_PY), "exec"), ns)

    colors = {}
    if color_assign is not None:
        names = [n.id for n in color_assign.targets[0].elts]
        colors.update(zip(names, ast.literal_eval(color_assign.value)))

    return {
        "ns": ns,
        "colors": colors,
        "BG_SPEED": scene_attrs.get("BG_SPEED", 3.0),
        "BG_SUBSTEPS": scene_attrs.get("BG_SUBSTEPS", 4),
        "SPAWN_MIN_MS": scene_attrs.get("SPAWN_MIN_MS", 1500),
        "SPAWN_MAX_MS": scene_attrs.get("SPAWN_MAX_MS", 4200),
    }


CCM = _load_ccm_anim()
NS = CCM["ns"]

BERG_PANORAMA = NS["BERG_PANORAMA"]
BERG_COLORS = NS["BERG_COLORS"]
TREE_COLORS = NS["TREE_COLORS"]
TREE_BACK_COLORS = NS["TREE_BACK_COLORS"]
DINO_COLORS = NS["DINO_COLORS"]
TREE_BAND = NS["TREE_BAND"]
TREE_BACK_BAND = NS["TREE_BACK_BAND"]
TREE_FRONT_BAND = NS["TREE_FRONT_BAND"]
TREE_BAND_W, TREE_LIFT, TREE_SPEED = (
    NS["TREE_BAND_W"], NS["TREE_LIFT"], NS["TREE_SPEED"])
TREE_BACK_W, TREE_BACK_LIFT, TREE_BACK_SPEED = (
    NS["TREE_BACK_W"], NS["TREE_BACK_LIFT"], NS["TREE_BACK_SPEED"])
TREE_FRONT_W, TREE_FRONT_LIFT, TREE_FRONT_SPEED = (
    NS["TREE_FRONT_W"], NS["TREE_FRONT_LIFT"], NS["TREE_FRONT_SPEED"])
BG_SCALE, BG_GAP = NS["BG_SCALE"], NS["BG_GAP"]
DINO_SCALE = 2           # Testumgebung: Dinos in doppelter Größe (Pixelart)
BG_SPEED = CCM["BG_SPEED"]
BG_SUBSTEPS = CCM["BG_SUBSTEPS"]
SPAWN_MIN_MS, SPAWN_MAX_MS = CCM["SPAWN_MIN_MS"], CCM["SPAWN_MAX_MS"]
BG_COLOR = CCM["colors"].get("BG", "#141a17")
BORDER_COLOR = CCM["colors"].get("BORDER", "#33403a")
BG, TEXT, MUTED, PANEL = BG_COLOR, "#e6efe8", "#8fa196", "#1d2420"


# ---------------------------------------------------------
# PNG einlesen (RGBA, 8 Bit, non-interlaced) und Dinos laden
# ---------------------------------------------------------
def _decode_png(path):
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Kein PNG: {path}")
    pos, w, h, idat = 8, None, None, bytearray()
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            if depth != 8 or ctype != 6:
                raise ValueError(f"Nur RGBA-8bit erwartet: {path}")
        elif tag == b"IDAT":
            idat += body
        pos += 12 + ln
    raw = zlib.decompress(bytes(idat))
    stride = w * 4
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        flt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if flt == 1:
            for i in range(4, stride):
                line[i] = (line[i] + line[i - 4]) & 255
        elif flt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif flt == 3:
            for i in range(stride):
                a = line[i - 4] if i >= 4 else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif flt == 4:
            for i in range(stride):
                a = line[i - 4] if i >= 4 else 0
                b, c = prev[i], prev[i - 4] if i >= 4 else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        rows.append([tuple(line[x:x + 4]) for x in range(0, stride, 4)])
    return rows


def _load_dino_specs():
    """Dino-Specs aus manifest.json + PNG-Frames (RGBA-Matrizen).

    Maße sind direkt auf DINO_SCALE skaliert, damit Layout und
    Kollisionsränder in der Szene ohne Sonderfälle stimmen.
    """
    man = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    specs = []
    for entry in man["dinos"]:
        frames = [_decode_png(ASSETS / fn) for fn in entry["frames"]]
        first = frames[0]
        w, h = len(first[0]), len(first)
        for fn, frame in zip(entry["frames"], frames):
            fw, fh = len(frame[0]), len(frame)
            if (fw, fh) != (w, h):
                raise ValueError(f"Frame-Maße uneinheitlich bei {fn}: "
                                 f"{fw}x{fh} statt {w}x{h}")
        foot = max(y for y, row in enumerate(first) if any(px[3] for px in row))
        specs.append({
            "name": entry["name"],
            "label": DISPLAY_NAMES.get(entry["name"], entry["name"]),
            "frames": frames,
            "faces": entry.get("faces", "left"),
            "speed": float(entry.get("speed", 12)),
            "frame_ms": float(entry.get("frame_ms", 700)),
            "fly": entry.get("fly", 0),
            "w": w * DINO_SCALE, "h": h * DINO_SCALE,
            "foot": foot * DINO_SCALE,
            "speed_fac": 1.0,
            "frame_fac": 1.0,
            "photos": {},          # {direction: (Phase1, Phase2)}
        })
    specs.sort(key=lambda s: s["speed"])   # Reihenfolge wie in ccm.py
    return specs


def _scene_height(specs):
    """Platz oberhalb der Grundlinie, den alle Ebenen brauchen."""
    tree_h = max(len(s) for s, _ in TREE_BAND)
    back_h = max(len(s) for s, _ in TREE_BACK_BAND)
    front_h = max(len(s) for s, _ in TREE_FRONT_BAND)
    bg_h = max(len(part) for part in BERG_PANORAMA) * BG_SCALE
    return max(max(s["h"] for s in specs),
               TREE_LIFT + tree_h, TREE_BACK_LIFT + back_h,
               TREE_FRONT_LIFT + front_h, BG_GAP + bg_h)


# ---------------------------------------------------------
# Szene (aufgebaut wie _DinoScene in ccm.py, aber regelbar)
# ---------------------------------------------------------
class _Runner:
    """Ein Dino auf der Animationsfläche."""

    def __init__(self, canvas, spec, x, direction, top):
        self.canvas = canvas
        self.spec = spec
        self.dir = direction
        self.photos = spec["photos"]
        self.x = float(x)
        self.top = top
        self.frame = 0
        self.clock = 0.0
        self.item = canvas.create_image(round(self.x), top, anchor="nw",
                                        image=self.photos[self.dir][0],
                                        tags="dino")


class TestScene:
    """Side-Scroller-Szene mit einstellbaren Geschwindigkeiten."""

    TICK_MS = 40
    MAX_RUNNERS = 5
    ENTRY_MARGIN = 70

    def __init__(self, parent, specs, width, height):
        self.w = width
        self.ground_y = height - 4
        self.specs = specs
        self.parade = tk.BooleanVar(value=True)
        self.running = True
        self.canvas = tk.Canvas(parent, width=width, height=height,
                                bg=BG_COLOR, highlightthickness=0)
        self.runners = []
        self._pending = []          # Parade: Spezies, die neu starten soll
        self._line = None
        self.spawn_clock = 250

        self._bg_items = []
        self._bg_x = 0.0
        self._bg_fac = 1.0
        self._bg_photos, self._bg_w, self._bg_h = self._build_bg()
        self._bg_k = -1

        bands = []
        for tag, band, width_, lift, colors, base in (
                ("trees_back", TREE_BACK_BAND, TREE_BACK_W, TREE_BACK_LIFT,
                 TREE_BACK_COLORS, TREE_BACK_SPEED),
                ("trees", TREE_BAND, TREE_BAND_W, TREE_LIFT,
                 TREE_COLORS, TREE_SPEED),
                ("front", TREE_FRONT_BAND, TREE_FRONT_W, TREE_FRONT_LIFT,
                 DINO_COLORS, TREE_FRONT_SPEED)):
            photo, h = self._build_band(band, width_, colors)
            bands.append({"tag": tag, "photo": photo, "w": width_, "h": h,
                          "lift": lift, "speed": base, "fac": 1.0,
                          "x": 0.0, "items": []})
        self._bands = bands

        self._build_photos()
        self.canvas.bind("<Configure>", self._on_resize)
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        if self.parade.get():
            self._spawn_parade()
        self._tick()

    # -- Vorbereitung -------------------------------------------------
    def _build_photos(self):
        """Beide Phasen jeder Spezies in beiden Richtungen vorrendern."""
        for spec in self.specs:
            variants = {}
            for direction in (1, -1):
                frames = spec["frames"]
                # PNG-Shapes schauen nach links; für rechts spiegeln
                if direction == 1:
                    frames = [[row[::-1] for row in frame] for frame in frames]
                variants[direction] = tuple(
                    tk.PhotoImage(data=NS["_png_pixels"](frame)).zoom(
                        DINO_SCALE, DINO_SCALE)
                    for frame in frames)
            spec["photos"] = variants

    def _build_bg(self):
        """Bergpanorama (2x) mit vorgerenderten Zwischenbildern."""
        h = max(len(part) for part in BERG_PANORAMA)
        width = sum(len(part[0]) for part in BERG_PANORAMA)
        px = [[(0, 0, 0, 0)] * width for _ in range(h)]
        x0 = 0
        for part in BERG_PANORAMA:
            pad = h - len(part)
            palette = NS["_palette_for"](part, BERG_COLORS)
            for y, row in enumerate(part):
                for x, index in enumerate(row):
                    if index < len(palette):
                        px[pad + y][x0 + x] = palette[index]
        px = NS["_scale_pixels"](px, BG_SCALE)
        photos = [tk.PhotoImage(data=NS["_png_pixels"](
            NS["_shift_columns"](px, k / BG_SUBSTEPS)))
            for k in range(BG_SUBSTEPS)]
        return photos, len(px[0]), len(px)

    def _build_band(self, band, width, colors):
        """Vegetationsreihe als ein Bild (unterkantenbuendig)."""
        h = max(len(sprite) for sprite, _ in band)
        px = [[(0, 0, 0, 0)] * width for _ in range(h)]
        for sprite, x0 in band:
            pad = h - len(sprite)
            palette = NS["_palette_for"](sprite, colors)
            for y, row in enumerate(sprite):
                for x, index in enumerate(row):
                    if 0 < index < len(palette):
                        px[pad + y][(x0 + x) % width] = palette[index]
        return tk.PhotoImage(data=NS["_png_pixels"](px)), h

    # -- Layout -------------------------------------------------------
    @property
    def _bg_y(self):
        return max(0, self.ground_y - BG_GAP - self._bg_h)

    def _band_top(self, band):
        return self.ground_y - band["lift"] + 1 - band["h"]

    def _draw_ground(self):
        if self._line is not None:
            self.canvas.delete(self._line)
        self._line = self.canvas.create_line(0, self.ground_y, self.w,
                                             self.ground_y,
                                             fill=BORDER_COLOR, tags="ground")
        self._restack()

    def _layout_bg(self):
        for item in self._bg_items:
            self.canvas.delete(item)
        self._bg_items = []
        self._bg_k = -1
        for i in range(self.w // self._bg_w + 2):
            self._bg_items.append(self.canvas.create_image(
                0, self._bg_y, anchor="nw", image=self._bg_photos[0],
                tags="bg"))
        self._restack()
        self._scroll_bg(0.0)

    def _layout_bands(self):
        for band in self._bands:
            for item in band["items"]:
                self.canvas.delete(item)
            band["items"] = []
            for _ in range(self.w // band["w"] + 2):
                band["items"].append(self.canvas.create_image(
                    0, self._band_top(band), anchor="nw",
                    image=band["photo"], tags=band["tag"]))
            self._scroll_band(band, 0.0)
        self._restack()

    def _restack(self):
        self.canvas.tag_lower("bg")
        self.canvas.tag_raise("trees_back")
        self.canvas.tag_raise("trees")
        self.canvas.tag_raise("ground")
        self.canvas.tag_raise("dino")
        self.canvas.tag_raise("front")

    def _on_resize(self, event):
        self.w = max(40, event.width)
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()

    # -- Bewegung -----------------------------------------------------
    def _scroll_bg(self, dt):
        if not self._bg_items:
            return
        self._bg_x = (self._bg_x + BG_SPEED * self._bg_fac * dt) % self._bg_w
        units = round(self._bg_x * BG_SUBSTEPS)
        x0, k = divmod(units, BG_SUBSTEPS)
        if k != self._bg_k:
            self._bg_k = k
            for item in self._bg_items:
                self.canvas.itemconfigure(item, image=self._bg_photos[k])
        for i, item in enumerate(self._bg_items):
            self.canvas.coords(item, i * self._bg_w - x0, self._bg_y)

    def _scroll_band(self, band, dt):
        if not band["items"]:
            return
        band["x"] = (band["x"] + band["speed"] * band["fac"] * dt) % band["w"]
        x0 = round(band["x"])
        top = self._band_top(band)
        for i, item in enumerate(band["items"]):
            self.canvas.coords(item, i * band["w"] - x0, top)

    def _fly(self, spec):
        if spec["fly"] == "canopy":
            return TREE_LIFT + self._bands[1]["h"]
        return spec["fly"]

    def _top_for(self, spec):
        foot = spec["foot"]
        fly = self._fly(spec)
        base = max(foot + 1, self.ground_y - fly) if fly else self.ground_y - 1
        return base - foot

    def _step_runner(self, r, dt):
        r.x += r.dir * r.spec["speed"] * r.spec["speed_fac"] * dt
        frame_fac = r.spec["frame_fac"]
        if frame_fac > 0:
            r.clock += dt * 1000.0 * frame_fac
            if r.clock >= r.spec["frame_ms"]:
                r.clock -= r.spec["frame_ms"]
                r.frame ^= 1
                self.canvas.itemconfigure(
                    r.item, image=r.photos[r.dir][r.frame])
        self.canvas.coords(r.item, round(r.x), r.top)

    # -- Dinos --------------------------------------------------------
    def _entry_free(self, direction):
        for r in self.runners:
            if direction > 0 and r.x < self.ENTRY_MARGIN:
                return False
            if direction < 0 and r.x + r.spec["w"] > self.w - self.ENTRY_MARGIN:
                return False
        return True

    def _spawn(self, spec, direction=None):
        if direction is None:
            richtungen = [1, -1]
            random.shuffle(richtungen)
            direction = next((d for d in richtungen if self._entry_free(d)),
                             None)
            if direction is None:
                return False
        x = -spec["w"] if direction > 0 else self.w
        self.runners.append(_Runner(self.canvas, spec, x, direction,
                                    self._top_for(spec)))
        self._restack()
        return True

    def _spawn_parade(self):
        """Alle Spezies gleichzeitig, verteilt über die Breite."""
        n = len(self.specs)
        for i, spec in enumerate(self.specs):
            direction = random.choice((1, -1))
            x = (i + 0.5) * self.w / n - spec["w"] / 2
            self.runners.append(_Runner(self.canvas, spec, x, direction,
                                        self._top_for(spec)))
        self._restack()

    def _tick(self):
        self.canvas.after(self.TICK_MS, self._tick)
        if not self.running:
            return
        dt = self.TICK_MS / 1000.0
        self._scroll_bg(dt)
        for band in self._bands:
            self._scroll_band(band, dt)
        for r in list(self.runners):
            self._step_runner(r, dt)
            if self._gone(r):
                self.canvas.delete(r.item)
                self.runners.remove(r)
                if self.parade.get():
                    self._pending.append(r.spec)
        self.spawn_clock -= self.TICK_MS
        while self._pending:
            if self._spawn(self._pending[0]):
                self._pending.pop(0)
            else:
                break                    # Rand blockiert, später erneut
        if self.parade.get():
            self.spawn_clock = 250       # Reserve für verlorene Spec
        elif self.spawn_clock <= 0:
            self._spawn_random()
            self.spawn_clock = random.randint(SPAWN_MIN_MS, SPAWN_MAX_MS)

    def _spawn_random(self):
        aktiv = {r.spec["name"] for r in self.runners}
        frei = [s for s in self.specs if s["name"] not in aktiv]
        if frei and len(self.runners) < self.MAX_RUNNERS:
            self._spawn(random.choice(frei))

    def _gone(self, r):
        return r.x > self.w + 2 or r.x + r.spec["w"] < -2

    # -- Steuerung von außen ------------------------------------------
    def set_bg_fac(self, value):
        self._bg_fac = value

    def set_band_fac(self, tag, value):
        for band in self._bands:
            if band["tag"] == tag:
                band["fac"] = value

    def set_running(self, running):
        self.running = running


# ---------------------------------------------------------
# UI
# ---------------------------------------------------------
class AnimTestApp:
    # (Anzeige, Band-Tag, ccm-Konstante, Basiswert)
    LAYERS = (
        ("Bergpanorama", None, "BG_SPEED", BG_SPEED),
        ("Vegetation hinten", "trees_back", "TREE_BACK_SPEED",
         TREE_BACK_SPEED),
        ("Vegetation mittlere Reihe", "trees", "TREE_SPEED", TREE_SPEED),
        ("Vordergrundflora", "front", "TREE_FRONT_SPEED", TREE_FRONT_SPEED),
    )

    def __init__(self, root):
        self.root = root
        self.specs = _load_dino_specs()
        root.title("ARK CCM – Animationsteststand (Dino-Shapes 2× + Hintergründe)")
        root.configure(bg=BG)

        self.scene = None
        self._preview_photos = []       # Referenzen gegen Garbage Collection

        self._build_scene_area()
        self._build_preview()
        self._build_controls()

    # -- Kopf: Animationsfläche ---------------------------------------
    def _build_scene_area(self):
        height = _scene_height(self.specs) + 8
        frame = tk.Frame(self.root, bg=BG, height=height)
        frame.pack(fill="x", padx=14, pady=(14, 4))
        frame.pack_propagate(False)
        self.scene = TestScene(frame, self.specs, 1000, height)
        self.scene.canvas.pack(fill="both", expand=True)

    # -- Frame-Vorschau (visuelle Shape-Kontrolle) --------------------
    def _build_preview(self):
        box = tk.LabelFrame(self.root, bg=BG, fg=MUTED,
                            text=" Frame-Vorschau (2×, beide Phasen – Blickrichtung links) ")
        box.pack(fill="x", padx=14, pady=(2, 4))
        row = tk.Frame(box, bg=BG)
        row.pack(anchor="w", padx=8, pady=4)
        for spec in self.specs:
            cell = tk.Frame(row, bg=BG)
            cell.pack(side="left", padx=6)
            for frame in spec["frames"]:
                photo = tk.PhotoImage(
                    data=NS["_png_pixels"](frame)).zoom(2, 2)
                self._preview_photos.append(photo)
                tk.Label(cell, image=photo, bg=BG).pack(side="left", padx=2)
            tk.Label(cell, text=spec["label"], bg=BG, fg=TEXT,
                     font=("Helvetica", 9, "bold")).pack()
            tk.Label(cell, text=f"{spec['speed']:.0f} px/s · "
                                f"{spec['frame_ms']:.0f} ms/Phase",
                     bg=BG, fg=MUTED, font=("Helvetica", 8)).pack()

    # -- Regler --------------------------------------------------------
    def _slider_row(self, row, label, init, cb, label_width=13):
        tk.Label(row, text=label, bg=BG, fg=TEXT, width=label_width,
                 anchor="w").pack(side="left")
        value_label = tk.Label(row, text=f"{init:.2f}×", bg=BG, fg=MUTED,
                               width=7, anchor="e")
        var = tk.DoubleVar(value=init)

        def on_change(_event=None):
            value = var.get()
            cb(value)
            value_label.config(text=f"{value:.2f}×")

        slider = ttk.Scale(row, from_=0.0, to=4.0, variable=var,
                           command=on_change, length=160)
        slider.pack(side="left", padx=(2, 4))
        value_label.pack(side="left")
        return var

    def _build_controls(self):
        box = tk.Frame(self.root, bg=BG)
        box.pack(fill="both", expand=True, padx=14, pady=(2, 8))

        # --- Dino-Regler ---------------------------------------------
        dino_box = tk.LabelFrame(
            box, bg=BG, fg=MUTED,
            text=" Dinos – Bewegungsgeschwindigkeit / Animationsgeschwindigkeit ")
        dino_box.pack(side="left", fill="both", expand=True, anchor="n",
                      padx=(0, 8))
        header = tk.Frame(dino_box, bg=BG)
        header.pack(fill="x", padx=8)
        tk.Label(header, text="", bg=BG, width=14).pack(side="left")
        tk.Label(header, text="Bewegung", bg=BG, fg=MUTED, width=19).pack(
            side="left", padx=(2, 4))
        tk.Label(header, text="Animation", bg=BG, fg=MUTED,
                 width=9).pack(side="left")
        self.dino_vars = []
        for spec in self.specs:
            row = tk.Frame(dino_box, bg=BG)
            row.pack(fill="x", padx=8, pady=1)
            tempo = self._slider_row(
                row, spec["label"], 1.0,
                lambda v, s=spec: s.__setitem__("speed_fac", v))
            anim = self._slider_row(
                row, "", 1.0,
                lambda v, s=spec: s.__setitem__("frame_fac", v))
            self.dino_vars.append((spec, tempo, anim))

        # --- Hintergrund-Regler ---------------------------------------
        bg_box = tk.LabelFrame(box, bg=BG, fg=MUTED,
                               text=" Hintergründe – Laufgeschwindigkeit ")
        bg_box.pack(side="left", fill="both", expand=True, anchor="n")
        self.band_vars = []
        for label, tag, key, base in self.LAYERS:
            row = tk.Frame(bg_box, bg=BG)
            row.pack(fill="x", padx=8, pady=1)

            def apply(value, tag=tag):
                if tag is None:
                    self.scene.set_bg_fac(value)
                else:
                    self.scene.set_band_fac(tag, value)

            var = self._slider_row(row, label, 1.0, apply, label_width=22)
            tk.Label(row, text=f"ccm: {base:g} px/s", bg=BG, fg=MUTED,
                     width=12, anchor="w").pack(side="left")
            self.band_vars.append((label, key, base, var))

        # --- Aktionszeile ---------------------------------------------
        actions = tk.Frame(self.root, bg=BG)
        actions.pack(fill="x", padx=14, pady=(0, 12))
        self.pause_btn = ttk.Button(actions, text="⏸ Pause",
                                    command=self.toggle_pause)
        self.pause_btn.pack(side="left")
        ttk.Button(actions, text="Reset (alle 1.00×)",
                   command=self.reset).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(actions, text="Parade (alle Dinos dauerhaft sichtbar)",
                        variable=self.scene.parade,
                        command=self._toggle_parade).pack(side="left",
                                                          padx=(16, 0))
        ttk.Button(actions, text="Korrekturwerte für ccm.py …",
                   command=self.show_corrections).pack(side="right")
        tk.Label(actions, text="Leertaste = Pause", bg=BG, fg=MUTED,
                 font=("Helvetica", 8)).pack(side="right", padx=(0, 12))
        self.root.bind("<space>", lambda _e: self.toggle_pause())

    # -- Aktionen ------------------------------------------------------
    def toggle_pause(self):
        self.scene.set_running(not self.scene.running)
        self.pause_btn.config(text="▶ Weiter" if not self.scene.running
                              else "⏸ Pause")

    def reset(self):
        for _spec, tempo, anim in self.dino_vars:
            tempo.set(1.0)
            anim.set(1.0)
        for _label, _key, _base, var in self.band_vars:
            var.set(1.0)

    def _toggle_parade(self):
        """Bei Umschalten die Dinos der Szene neu aufstellen."""
        scene = self.scene
        for r in list(scene.runners):
            scene.canvas.delete(r.item)
        scene.runners.clear()
        scene._pending.clear()
        if scene.parade.get():
            scene._spawn_parade()
        else:
            scene.spawn_clock = 100

    # -- Korrekturwerte --------------------------------------------------
    def correction_text(self):
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            f"Korrekturwerte für ccm.py  (erstellt {now}, tools/anim_test.py)",
            "",
            "Faktor 1.00 = unverändert.  Nur Zeilen mit „← geändert“",
            "müssen in ccm.py angepasst werden.",
            "",
            "# --- DINO_RUNNERS (ccm.py) – Basiswerte: manifest.json ---",
        ]
        ccm_names = {"Brontosaurus", "Triceratops", "T-Rex", "Pteranodon"}
        for spec, tempo, anim in self.dino_vars:
            speed = spec["speed"] * tempo.get()
            if anim.get() > 0:
                frame_txt = f"frame_ms={round(spec['frame_ms'] / anim.get())}"
            else:
                frame_txt = "frame_ms=… (Anim-Regler auf 0 – Stillstand)"
            marks = []
            if abs(tempo.get() - 1) > 1e-9:
                marks.append(f"Tempo {tempo.get():.2f}×")
            if abs(anim.get() - 1) > 1e-9:
                marks.append(f"Anim {anim.get():.2f}×")
            mark = f"   ← geändert ({', '.join(marks)})" if marks else ""
            note = ""
            if spec["label"] not in ccm_names:
                note = ("   ← NEU: fehlt noch in DINO_RUNNERS von ccm.py "
                        "(Sprites zusätzlich einpacken, z. B. über "
                        "tools/sprites.py)")
            lines.append(f"  {spec['label']:<14} speed={round(speed):<4} "
                         f"{frame_txt}{mark}{note}")
        lines += ["", "# --- Ebenen (Konstanten in ccm.py) ---"]
        for label, _tag, key, base in self.LAYERS:
            var = next(v for l, _k, _b, v in self.band_vars if l == label)
            value = base * var.get()
            mark = "" if abs(var.get() - 1) < 1e-9 else "   ← geändert"
            if key == "BG_SPEED":
                lines.append(f"  {key:<17} = {base:g} → {value:.1f}"
                             f"   ({label}, Klassenattribut in _DinoScene)"
                             f"{mark}")
            else:
                lines.append(f"  {key:<17} = {base:g} → {value:.1f}"
                             f"   ({label}){mark}")
        lines += [
            "",
            "# --- Hinweise ---",
            "# * Tempo-/Anim-Regler auf 0 friert Bewegung bzw. Phase ein",
            "#   (nur zum Prüfen gedacht, nicht nach ccm.py übernehmen).",
            "# * Dino-Tempo in ccm.py: int (px/s), Animzeit: int (ms).",
            "# * BG_SPEED ist Klassenattribut von _DinoScene.",
            "# * Neuer Dino STEGO: Sprites in ccm.py einpacken und in",
            "#   DINO_RUNNERS aufnehmen, Reihenfolge nach Tempo sortiert.",
        ]
        return "\n".join(lines)

    def show_corrections(self):
        win = tk.Toplevel(self.root)
        win.title("Korrekturwerte für ccm.py")
        win.configure(bg=PANEL)
        win.transient(self.root)
        status = tk.Label(win, text="", bg=PANEL, fg=MUTED,
                          font=("Helvetica", 8))

        text = tk.Text(win, width=88, height=26, bg=BG_COLOR, fg="#e6efe8",
                       insertbackground="#e6efe8", relief="flat",
                       font=("Monospace", 10))
        text.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        content = self.correction_text()
        text.insert("1.0", content)
        text.config(state="disabled")

        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(content)
            status.config(text="In die Zwischenablage kopiert.")

        def save():
            out = ROOT / "tmp" / "anim_korrekturwerte.txt"
            out.parent.mkdir(exist_ok=True)
            out.write_text(content + "\n", encoding="utf-8")
            status.config(text=f"Gespeichert: {out}")

        btns = tk.Frame(win, bg=PANEL)
        btns.pack(fill="x", padx=10, pady=(0, 2))
        ttk.Button(btns, text="In Zwischenablage kopieren",
                   command=copy).pack(side="left")
        ttk.Button(btns, text="Als Datei speichern (tmp/)",
                   command=save).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Schließen",
                   command=win.destroy).pack(side="right")
        status.pack(anchor="w", padx=10, pady=(0, 10))


def main():
    root = tk.Tk()
    AnimTestApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
