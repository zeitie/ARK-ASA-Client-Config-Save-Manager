#!/usr/bin/env python3
"""Dino-Vorlage isolieren, skalieren und zweite Bewegungsphasen erzeugen.

    python3 tools/prepare_dino_sprites.py --source tmp/dino_pixel_by_luis_d_valerio.png

Ausgabe standardmaessig nach assets/dinos/:
  original.png, isolated/<NAME>.png, <NAME>_1.png, <NAME>_2.png,
  overview.png und manifest.json.

Die zweite Phase wird als zusammenhaengende Mesh-Verformung erzeugt. Beine
bewegen sich gegenlaeufig, Kopf und Schwanz leicht mit; beim Ptera schlagen
beide Fluegel gegeneinander.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("PTERA", "BRONTO", "TRICERATOPS", "TREX", "STEGO")
EXPECTED = {
    "PTERA": (0.228, 0.204),
    "BRONTO": (0.801, 0.262),
    "TRICERATOPS": (0.462, 0.525),
    "TREX": (0.257, 0.828),
    "STEGO": (0.767, 0.788),
}
TARGETS = {
    "PTERA": (48, 36),
    "BRONTO": (48, 48),
    "TRICERATOPS": (54, 38),
    "TREX": (48, 36),
    "STEGO": (54, 38),
}
SPECS = {
    "PTERA": {"speed": 44, "frame_ms": 460, "fly": "canopy"},
    "BRONTO": {"speed": 11, "frame_ms": 900},
    "TRICERATOPS": {"speed": 16, "frame_ms": 780},
    "TREX": {"speed": 22, "frame_ms": 620},
    "STEGO": {"speed": 18, "frame_ms": 700},
}


@dataclass
class Component:
    area: int
    bbox: tuple[int, int, int, int]
    mask: bytes

    @property
    def center(self):
        x0, y0, x1, y1 = self.bbox
        return (x0 + x1) / 2, (y0 + y1) / 2


@dataclass(frozen=True)
class Movement:
    cx: float
    cy: float
    sx: float
    sy: float
    dx: float
    dy: float


def leg(cx, direction, amp=0.038, lift=0.028):
    return Movement(cx, 0.86, 0.095, 0.20, direction * amp, -lift)


def head(cx, cy, dx, dy=0.025):
    return Movement(cx, cy, 0.14, 0.18, dx, dy)


def tail(cx, cy, dx, dy):
    return Movement(cx, cy, 0.16, 0.20, dx, dy)


MOVEMENTS = {
    "PTERA": (
        Movement(0.63, 0.18, 0.30, 0.23, -0.025, 0.22),
        Movement(0.67, 0.82, 0.30, 0.23, -0.020, -0.22),
        head(0.16, 0.52, -0.015),
        tail(0.90, 0.65, 0.010, -0.05),
    ),
    "BRONTO": (
        leg(0.34, 1), leg(0.57, -1), leg(0.78, 1),
        head(0.16, 0.18, -0.012), tail(0.92, 0.78, 0.012, -0.045),
    ),
    "TRICERATOPS": (
        leg(0.25, 1), leg(0.50, -1), leg(0.73, 1),
        head(0.16, 0.43, -0.015), tail(0.90, 0.67, 0.012, 0.045),
    ),
    "TREX": (
        leg(0.46, 1, 0.060, 0.040), leg(0.68, -1, 0.060, 0.040),
        head(0.14, 0.18, 0.018), tail(0.88, 0.78, -0.015, 0.050),
        Movement(0.28, 0.55, 0.10, 0.14, -0.015, 0.020),
    ),
    "STEGO": (
        leg(0.25, 1), leg(0.50, -1), leg(0.73, 1),
        head(0.15, 0.60, -0.015), tail(0.90, 0.67, 0.012, -0.045),
        Movement(0.55, 0.20, 0.25, 0.18, 0.0, -0.018),
    ),
}


def alpha_bbox(image: Image.Image) -> tuple[int, int, int, int]:
    mask = image.getchannel("A").point(lambda value: 255 if value >= 16 else 0)
    bbox = mask.getbbox()
    if not bbox:
        raise ValueError("Bild enthaelt keine sichtbaren Pixel")
    return bbox


def components(image: Image.Image) -> list[Component]:
    """Achtfach zusammenhaengende Alphakomponenten ohne Zusatzpakete."""
    w, h = image.size
    mask = bytearray(1 if value >= 16 else 0
                     for value in image.getchannel("A").tobytes())
    found = []
    for index, value in enumerate(mask):
        if not value:
            continue
        mask[index] = 0
        stack = [index]
        member_mask = bytearray(w * h)
        min_x = max_x = index % w
        min_y = max_y = index // w
        area = 0
        while stack:
            current = stack.pop()
            member_mask[current] = 1
            y, x = divmod(current, w)
            area += 1
            min_x, max_x = min(min_x, x), max(max_x, x)
            min_y, max_y = min(min_y, y), max(max_y, y)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if not dx and not dy:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        neighbor = ny * w + nx
                        if mask[neighbor]:
                            mask[neighbor] = 0
                            stack.append(neighbor)
        if area >= 1000:
            found.append(Component(area, (min_x, min_y, max_x + 1, max_y + 1),
                                   bytes(member_mask)))
    return found


def assign_components(image: Image.Image) -> dict[str, Component]:
    found = components(image)
    if len(found) != 5:
        raise ValueError(f"Erwartet fuenf Dinos, gefunden: {len(found)}")
    w, h = image.size
    best = None
    for permutation in itertools.permutations(found):
        cost = 0.0
        for name, component in zip(ORDER, permutation):
            cx, cy = component.center
            ex, ey = EXPECTED[name]
            cost += (cx / w - ex) ** 2 + (cy / h - ey) ** 2
        if best is None or cost < best[0]:
            best = cost, permutation
    return dict(zip(ORDER, best[1]))


def isolate(image: Image.Image, component: Component, margin: int = 12) -> Image.Image:
    # Nur die zugehoerige Alphakomponente uebernehmen. Nachbar-Dinos koennen
    # sonst in den rechteckigen Crop hineinragen.
    masked = image.copy()
    mask = Image.frombytes("L", image.size, component.mask).point(
        lambda value: 255 if value else 0)
    masked.putalpha(Image.composite(image.getchannel("A"),
                                    Image.new("L", image.size, 0), mask))
    image = masked
    x0, y0, x1, y1 = component.bbox
    ox, oy = x0 - margin, y0 - margin
    box = (max(0, ox), max(0, oy),
           min(image.width, x1 + margin), min(image.height, y1 + margin))
    crop = image.crop(box)
    result = Image.new("RGBA", (x1 - x0 + 2 * margin, y1 - y0 + 2 * margin))
    result.alpha_composite(crop, (box[0] - ox, box[1] - oy))
    return result


def phase_two(image: Image.Image, name: str, grid: int = 24) -> Image.Image:
    """Erzeugt Phase 2 durch eine stetige, lokale Mesh-Verformung."""
    x0, y0, x1, y1 = alpha_bbox(image)
    bw, bh = x1 - x0, y1 - y0
    movements = MOVEMENTS[name]
    vertices = []
    for gy in range(grid + 1):
        row = []
        v = gy / grid
        for gx in range(grid + 1):
            u = gx / grid
            dx = dy = 0.0
            for move in movements:
                weight = math.exp(-((u - move.cx) / move.sx) ** 2
                                  -((v - move.cy) / move.sy) ** 2)
                dx += move.dx * weight
                dy += move.dy * weight
            # Ausgabekoordinate minus gewuenschte Bewegung = Quellkoordinate.
            row.append((x0 + (u - dx) * bw, y0 + (v - dy) * bh))
        vertices.append(row)

    mesh = []
    for gy in range(grid):
        for gx in range(grid):
            left, right = gx / grid * image.width, (gx + 1) / grid * image.width
            top, bottom = gy / grid * image.height, (gy + 1) / grid * image.height
            nw = vertices[gy][gx]
            sw = vertices[gy + 1][gx]
            se = vertices[gy + 1][gx + 1]
            ne = vertices[gy][gx + 1]
            mesh.append(((round(left), round(top), round(right), round(bottom)),
                         (*nw, *sw, *se, *ne)))
    return image.transform(image.size, Image.Transform.MESH, mesh,
                           resample=Image.Resampling.BICUBIC,
                           fillcolor=(0, 0, 0, 0))


def fit_pair(first: Image.Image, second: Image.Image, name: str):
    """Beide Phasen mit identischem Massstab und identischer Position skalieren."""
    target_w, target_h = TARGETS[name]
    x0, y0, x1, y1 = alpha_bbox(first)
    margin = 24
    box = (max(0, x0 - margin), max(0, y0 - margin),
           min(first.width, x1 + margin), min(first.height, y1 + margin))
    first = first.crop(box)
    second = second.crop(box)
    scale = min((target_w - 4) / first.width, (target_h - 4) / first.height)
    size = (max(1, round(first.width * scale)), max(1, round(first.height * scale)))
    first = first.resize(size, Image.Resampling.LANCZOS)
    second = second.resize(size, Image.Resampling.LANCZOS)
    frames = []
    for image in (first, second):
        canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
        x = (target_w - image.width) // 2
        y = ((target_h - image.height) // 2 if name == "PTERA"
             else target_h - image.height - 2)
        canvas.alpha_composite(image, (x, y))
        frames.append(canvas)
    return frames


def overview(frames: dict[str, list[Image.Image]], path: Path) -> None:
    scale = 4
    cell_w = max(image.width for pair in frames.values() for image in pair) * scale + 24
    cell_h = max(image.height for pair in frames.values() for image in pair) * scale + 48
    sheet = Image.new("RGBA", (cell_w * 2, cell_h * len(frames)), (20, 26, 23, 255))
    draw = ImageDraw.Draw(sheet)
    for row, name in enumerate(ORDER):
        for column, image in enumerate(frames[name]):
            x = column * cell_w + 12
            y = row * cell_h + 28
            draw.text((x, row * cell_h + 8), f"{name}  Phase {column + 1}",
                      fill=(230, 239, 232, 255))
            sheet.alpha_composite(image.resize(
                (image.width * scale, image.height * scale),
                Image.Resampling.NEAREST), (x, y))
    sheet.save(path, optimize=True)


def generate(source: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    (output / "isolated").mkdir(exist_ok=True)
    original = output / "original.png"
    if source.resolve() != original.resolve():
        shutil.copyfile(source, original)
    image = Image.open(original).convert("RGBA")
    assigned = assign_components(image)
    all_frames = {}
    manifest = []
    for name in ORDER:
        component = assigned[name]
        isolated = isolate(image, component)
        isolated.save(output / "isolated" / f"{name}.png", optimize=True)
        second = phase_two(isolated, name)
        frames = fit_pair(isolated, second, name)
        all_frames[name] = frames
        for index, frame in enumerate(frames, 1):
            frame.save(output / f"{name}_{index}.png", optimize=True)
        spec = SPECS[name]
        manifest.append({
            "name": name,
            "frames": [f"{name}_1.png", f"{name}_2.png"],
            "width": TARGETS[name][0], "height": TARGETS[name][1],
            "faces": "left", **spec,
        })
        print(f"{name:12s} Quelle {component.bbox} -> "
              f"{TARGETS[name][0]}x{TARGETS[name][1]}")
    overview(all_frames, output / "overview.png")
    (output / "manifest.json").write_text(json.dumps({
        "source": "dino_pixel_by_luis_d_valerio.png",
        "artist": "Luis D. Valerio",
        "dinos": manifest,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=ROOT / "assets/dinos/original.png")
    parser.add_argument("--output", type=Path, default=ROOT / "assets/dinos")
    args = parser.parse_args()
    generate(args.source, args.output)


if __name__ == "__main__":
    main()
