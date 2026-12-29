import base64
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pack_sprites as pk                                  # noqa: E402
import sprites                                             # noqa: E402


class BitPackingTests(unittest.TestCase):
    def test_msb_first_and_row_padding(self):
        self.assertEqual(pk.pack_bits((bytes((1, 2, 3)),)), b"\x29\x80")
        self.assertEqual(pk.pack_bits((bytes((1,)), bytes((2,)))),
                         b"\x20\x40")

    def test_roundtrip_with_row_padding(self):
        for width in range(1, 35):
            rows = tuple(bytes((x + y * 3) % 8 for x in range(width))
                         for y in range(5))
            raw = pk.pack_bits(rows)
            self.assertEqual(len(raw), 5 * ((width * 3 + 7) // 8))
            self.assertEqual(pk.unpack_bits(raw, width, 5), rows)

    def test_all_project_sprites_roundtrip(self):
        packed = pk.read_packed((ROOT / "ccm.py").read_text(encoding="utf-8"))
        self.assertTrue(packed)
        for name, entry in packed.items():
            with self.subTest(sprite=name):
                _w, _h, rows, colors = pk.unpack(entry)
                self.assertLessEqual(len(colors), 7)
                self.assertTrue(all(v <= len(colors) for row in rows for v in row))
                self.assertEqual(pk.pack(rows, colors), entry)

    def test_old_one_byte_format_migrates_without_pixel_changes(self):
        rows = (bytes((0, 1, 2, 3, 1)), bytes((3, 2, 1, 0, 0)))
        raw = b"".join(rows)
        blob = base64.b85encode(zlib.compress(raw, 9)).decode("ascii")
        migrated = pk.migrate_entry((5, 2, blob))
        _w, _h, actual, colors = pk.unpack(migrated)
        self.assertEqual(actual, rows)
        self.assertEqual(colors, pk.BASE_COLORS)

    def test_palette_limit(self):
        colors = tuple((i, i, i) for i in range(8))
        with self.assertRaises(ValueError):
            pk.palette_hex(colors)

    def test_apply_rejects_incompatible_old_renderer(self):
        source = (ROOT / "ccm.py").read_text(encoding="utf-8")
        source = source.replace("def _palette_for", "def _old_palette_for", 1)
        with self.assertRaisesRegex(ValueError, "alten ASCII-Renderer"):
            pk.apply(source)

    def test_apply_is_idempotent_for_current_renderer(self):
        source = (ROOT / "ccm.py").read_text(encoding="utf-8")
        updated, _pixels, _encoded = pk.apply(source)
        self.assertEqual(updated, source)


class PaletteTests(unittest.TestCase):
    def test_only_legacy_palette_is_overridden(self):
        base = pk.palette_rgba(pk.BASE_COLORS)
        override = ((0, 0, 0, 0), (1, 2, 3, 255),
                    (4, 5, 6, 255), (7, 8, 9, 255))
        custom = base[:-1] + ((200, 100, 50, 255),)
        self.assertEqual(pk.merge_palettes(base, override), override)
        self.assertEqual(pk.merge_palettes(custom, override), custom)

    def test_rgb_import_quantizes_and_preserves_transparency(self):
        colors = ((255, 0, 0), (0, 255, 0), (0, 0, 255),
                  (255, 255, 0), (255, 0, 255), (0, 255, 255),
                  (20, 40, 60), (200, 150, 100), (90, 80, 70))
        image = Image.new("RGBA", (5, 2), (0, 0, 0, 0))
        for i, color in enumerate(colors):
            image.putpixel((i % 5, i // 5), color + (255,))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rgb.png"
            image.save(path)
            rows, palette = sprites.to_indexed(path, scale=1)

        self.assertLessEqual(len(palette), 7)
        self.assertEqual(rows[1][4], 0)       # neunte Zelle bleibt transparent
        indices = {v for row in rows for v in row}
        self.assertIn(0, indices)
        self.assertLessEqual(max(indices), 7)
        entry = pk.pack(rows, palette)
        self.assertEqual(pk.unpack(entry)[2:], (rows, palette))

    def test_enclosed_background_color_is_not_erased(self):
        green = pk.BASE_COLORS[0]
        black = (0, 0, 0)
        image = Image.new("RGBA", (5, 5), green + (255,))
        for i in range(1, 4):
            for x, y in ((i, 1), (i, 3), (1, i), (3, i)):
                image.putpixel((x, y), black + (255,))
        # Das gruene Zentrum ist von einem schwarzen Rahmen eingeschlossen
        # und darf nicht mit dem ebenfalls gruenen Aussenbereich entfernt werden.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "enclosed.png"
            image.save(path)
            rows, palette = sprites.to_indexed(path, scale=1)

        self.assertEqual(rows[0][0], 0)       # Aussenbereich ist Hintergrund
        self.assertNotEqual(rows[1][1], 0)    # schwarzer Rahmen bleibt
        self.assertNotEqual(rows[2][2], 0)    # eingeschlossene Fuellung bleibt
        self.assertEqual(set(palette), {green, black})

    def test_preview_background_with_shape_touching_corners(self):
        image = Image.new("RGBA", (3, 2), sprites.BG + (255,))
        red = (255, 0, 0, 255)
        image.putpixel((0, 1), red)
        image.putpixel((2, 1), red)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "preview.png"
            image.save(path)
            rows, _palette = sprites.to_indexed(path, scale=1)

        self.assertEqual(rows[0][0], 0)
        self.assertNotEqual(rows[1][0], 0)
        self.assertNotEqual(rows[1][2], 0)

    def test_alpha_png_keeps_background_colored_shape_pixels(self):
        image = Image.new("RGBA", (2, 1), (0, 0, 0, 0))
        image.putpixel((1, 0), sprites.BG + (255,))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "alpha.png"
            image.save(path)
            rows, palette = sprites.to_indexed(path, scale=1)

        self.assertEqual(rows[0][0], 0)
        self.assertNotEqual(rows[0][1], 0)
        self.assertEqual(palette, (sprites.BG,))

    def test_png_roundtrip_with_seven_colors_is_exact(self):
        colors = ((255, 0, 0), (0, 255, 0), (0, 0, 255),
                  (255, 255, 0), (255, 0, 255), (0, 255, 255),
                  (20, 40, 60))
        image = Image.new("RGBA", (4, 2), (0, 0, 0, 0))
        for i, color in enumerate(colors):
            image.putpixel((i % 4, i // 4), color + (255,))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.png"
            exported = Path(directory) / "exported.png"
            image.save(source)
            rows, palette = sprites.to_indexed(source, scale=1)
            self.assertEqual(len(palette), 7)
            sprites.to_image(rows, 1, pk.palette_rgba(palette)).save(exported)
            actual_rows, actual_palette = sprites.to_indexed(exported, scale=1)

        self.assertEqual(actual_rows, rows)
        self.assertEqual(actual_palette, palette)


if __name__ == "__main__":
    unittest.main()
