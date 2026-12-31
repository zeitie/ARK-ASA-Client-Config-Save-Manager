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
import os
import random
import struct
import sys
import tkinter as tk
import zlib
from datetime import datetime
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "dinos"
CCM_PY = ROOT / "ccm.py"

DISPLAY_NAMES = {}       # Label = Name aus ccm.py (DINO_RUNNERS)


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
    helper_srcs = []
    scene_cls_src = None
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
        elif isinstance(node, ast.FunctionDef):
            if node.name == "_png_pixels":
                png_pixels_src = node_lines(node)
            elif node.name in ("_load_png_px", "_scale_to_width",
                               "_make_seamless"):
                helper_srcs.append(node_lines(node))
        elif isinstance(node, ast.ClassDef):
            if node.name == "_DinoRunner":
                runner_cls = node
            elif node.name == "_DinoScene":
                scene_cls_src = node_lines(node)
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
    # Danach die _DinoScene-Klasse (Landschafts-/Baumreihen-Aufbau).
    code = ("\n".join(helper_srcs) + "\n"
            + png_pixels_src + "\n"
            + "".join(lines[segment.lineno - 1:runner_cls.lineno - 1])
            + "\n" + (scene_cls_src or ""))
    ns = {"zlib": zlib, "base64": base64, "struct": struct, "random": random,
          "os": os, "tk": tk, "__file__": str(CCM_PY)}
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

DINO_COLORS = NS["DINO_COLORS"]
BG_SPEED = CCM["BG_SPEED"]
BG_SUBSTEPS = CCM["BG_SUBSTEPS"]
SPAWN_MIN_MS, SPAWN_MAX_MS = CCM["SPAWN_MIN_MS"], CCM["SPAWN_MAX_MS"]
TREE_TILE_SPEED = NS["TREE_TILE_SPEED"]
BG_COLOR = CCM["colors"].get("BG", "#141a17")

# --- 4-Bit-Ebenen (fern + Vordergrund) aus den extrahierten Assets ------
ROOT_ASSETS = CCM_PY.parent / "assets"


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




def _load_rgba_tile(path):
    """Kachel-PNG (8-Bit RGBA) als RGBA-Matrix laden."""
    return _decode_png(path)


def _try_tile(name):
    path = ROOT_ASSETS / name
    try:
        return _load_rgba_tile(path)
    except (OSError, ValueError):
        print(f"Hinweis: {name} fehlt - Ebene entfaellt ("
              f"tools/make_vegetation_tiles.py)", file=sys.stderr)
        return None


# (Kachel, Canvas-Tag, Tempo px/s, lift): fern = zwischen Landschaft und
# Baumreihe, Vordergrund = vor den Dinos, Unterkante im Boden
TILE_FAR = _try_tile("hintergrund_kachel.png")
TILE_FRONT = _try_tile("vordergrund_kachel.png")
TILE_FAR_SPEED = 4.2       # zwischen Landschaft (3) und Baumreihe (5.8)
TILE_FRONT_SPEED = 9.0     # naeher als die Dinos -> schneller
BORDER_COLOR = CCM["colors"].get("BORDER", "#33403a")
BG, TEXT, MUTED, PANEL = BG_COLOR, "#e6efe8", "#8fa196", "#1d2420"


# ---------------------------------------------------------
# PNG einlesen (RGBA, 8 Bit, non-interlaced) und Dinos laden
# ---------------------------------------------------------
def _load_dino_specs():
    """Dino-Specs aus ccm.py übernehmen (DINO_RUNNERS, eine Phase je Dino).

    Die Skalierung (zoom) kommt pro Dino aus ccm.py und folgt den
    Größenverhältnissen der Jurassic-Szene-Vorlage.
    """
    specs = []
    for spec in NS["DINO_RUNNERS"]:
        sprite = spec["frames"][0]
        foot = max(y for y, row in enumerate(sprite) if any(row))
        specs.append({
            "name": spec["name"],
            "label": DISPLAY_NAMES.get(spec["name"], spec["name"]),
            "frames": (sprite,),
            "faces": spec["faces"],
            "speed": float(spec["speed"]),
            "frame_ms": float(spec["frame_ms"]),
            "fly": spec["fly"],
            "zoom": spec["zoom"],
            "w": spec["w"], "h": spec["h"], "foot": spec["foot"],
            "speed_fac": 1.0,
            "frame_fac": 1.0,
            "photos": {},          # {direction: (Phase1, ...)}
        })
    return specs   # ccm.py liefert bereits nach Tempo sortiert


def _scene_height(specs):
    """Platz oberhalb der Grundlinie: die Dinos dominieren; Landschaft und
    Baumreihe skalieren sich an die Flaeche (siehe _DinoScene._build_bg)."""
    return max(s["h"] for s in specs)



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
    BG_SUBSTEPS = BG_SUBSTEPS   # Zwischenbilder des Landschaftsscrolls (ccm.py)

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
        self._bg_k = -1
        self._bg_built = None
        self._bands = []
        self._refresh_bg()          # Landschaft + Baumreihe + 4-Bit-Ebenen
        for band in self._bands:
            band.setdefault("fac", 1.0)   # Tempo-Regler

        photos_all = self._build_photos()   # ccm.py: {name: {direction: Phasen}}
        for spec in self.specs:
            spec["photos"] = photos_all.get(spec["name"], {})
        self.canvas.bind("<Configure>", self._on_resize)
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        if self.parade.get():
            self._spawn_parade()
        self._tick()

    # -- Vorbereitung -------------------------------------------------
    # _build_photos kommt aus ccm.py (gebunden, s. u.)

    # -- Layout -------------------------------------------------------
    def _refresh_bg(self):
        """ccm-Landschaft + Baumreihe, dann die beiden 4-Bit-Ebenen anfuegen."""
        NS["_DinoScene"]._refresh_bg(self)
        self._refresh_vegetation_layers()

    def _refresh_vegetation_layers(self):
        """Fern- und Vordergrund-Ebene aus den 4-Bit-Kacheln aufbauen.

        Beide folgen dem Landschafts-Massstab (self._bg_s); die ferne
        Ebene liegt zwischen Landschaft und Baumreihe, die Vordergrund-
        Ebene vor den Dinos (Unterkante im Boden, siehe lift).
        """
        far, front = [], []
        for tile, tag, speed, lift in ((TILE_FAR, "bg_far", TILE_FAR_SPEED, 0),
                                       (TILE_FRONT, "front", TILE_FRONT_SPEED,
                                        -5)):
            if not tile or not self._bg_s:
                continue
            px = NS["_scale_to_width"](
                tile, max(8, round(len(tile[0]) * self._bg_s)))
            try:
                photo = tk.PhotoImage(data=NS["_png_pixels"](px))
            except tk.TclError:
                continue
            band = {"tag": tag, "photo": photo, "w": len(px[0]), "h": len(px),
                    "lift": lift, "speed": speed, "fac": 1.0, "x": 0.0,
                    "items": []}
            (far if tag == "bg_far" else front).append(band)
        self._bands = far + self._bands + front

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
        self.canvas.tag_raise("bg_far")
        self.canvas.tag_raise("trees")
        self.canvas.tag_raise("ground")
        self.canvas.tag_raise("dino")
        self.canvas.tag_raise("front")

    def _on_resize(self, event):
        self.w = max(40, event.width)
        self._refresh_bg()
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
        band["x"] = (band["x"] + band["speed"] * band.get("fac", 1.0) * dt) % band["w"]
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
                phases = r.photos[r.dir]
                if len(phases) > 1:      # mehrphasige Figuren wechseln
                    r.frame ^= 1
                    self.canvas.itemconfigure(
                        r.item, image=phases[r.frame])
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
# Hintergruende aus ccm.py: Landschaft + Baumreihe uebernehmen
# (_build_bg/_build_tree_band/_refresh_bg/_bg_y werden gebunden,
# die alten Berg-/Vegetationsbänder der Testumgebung sind entfallen)
# ---------------------------------------------------------
for _m in ("_build_bg", "_build_tree_band", "_bg_y", "_fly", "_build_photos"):
    setattr(TestScene, _m, getattr(NS["_DinoScene"], _m))


# ---------------------------------------------------------
# UI
# ---------------------------------------------------------
class AnimTestApp:
    # (Anzeige, Band-Tag, ccm-Konstante, Basiswert)
    LAYERS = (
        ("Landschaft", None, "BG_SPEED", BG_SPEED),
        ("Fernbegruenung", "bg_far", "TILE_FAR_SPEED", TILE_FAR_SPEED),
        ("Baumreihe", "trees", "TREE_TILE_SPEED", TREE_TILE_SPEED),
        ("Vordergrundflora", "front", "TILE_FRONT_SPEED", TILE_FRONT_SPEED),
    )

    def __init__(self, root):
        self.root = root
        self.specs = _load_dino_specs()
        root.title("ARK CCM – Animationsteststand (Dinos + Hintergründe aus ccm.py)")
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
                            text=" Frame-Vorschau (2 Phasen, Anzeige-Skalierung aus ccm.py) ")
        box.pack(fill="x", padx=14, pady=(2, 4))
        row = tk.Frame(box, bg=BG)
        row.pack(anchor="w", padx=8, pady=4)
        for spec in self.specs:
            cell = tk.Frame(row, bg=BG)
            cell.pack(side="left", padx=6)
            for phase in NS["_walk_phases"](spec["frames"][0],
                                            spec["faces"], spec["fly"]):
                photo = tk.PhotoImage(data=NS["_sprite_png"](
                    NS["_scale_sprite"](phase, spec["zoom"])))
                self._preview_photos.append(photo)
                tk.Label(cell, image=photo, bg=BG).pack(side="left", padx=2)
            tk.Label(cell, text=spec["label"], bg=BG, fg=TEXT,
                     font=("Helvetica", 9, "bold")).pack()
            tk.Label(cell, text=f"{spec['speed']:.0f} px/s · "
                                f"zoom {spec['zoom']:g}",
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
            "# --- DINO_RUNNERS (ccm.py) – Basiswerte aus der Jurassic-Szene-Vorlage ---",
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
            elif key == "TREE_TILE_SPEED":
                lines.append(f"  {key:<17} = {base:g} → {value:.1f}"
                             f"   ({label}){mark}")
            else:
                lines.append(f"  {key:<17} = {base:g} → {value:.1f}"
                             f"   ({label}, nur anim_test — Kachel: "
                             f"tools/make_vegetation_tiles.py){mark}")
        lines += [
            "",
            "# --- Hinweise ---",
            "# * Tempo-/Anim-Regler auf 0 friert Bewegung bzw. Phase ein",
            "#   (nur zum Prüfen gedacht, nicht nach ccm.py übernehmen).",
            "# * Dino-Tempo in ccm.py: int (px/s), Animzeit: int (ms).",
            "# * BG_SPEED ist Klassenattribut von _DinoScene (Landschaft),",
            "#   TREE_TILE_SPEED die Konstante für die Baumreihe.",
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
