"""Prüft die in ccm.py eingebetteten Hintergrund-PNGs ohne GUI-Start."""
import ast
import base64
import struct
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_embedded_decoder():
    tree = ast.parse((ROOT / "ccm.py").read_text(encoding="utf-8"))
    assets = None
    decoder = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "ASSET_PNG"
                for target in node.targets):
            assets = ast.literal_eval(node.value)
        elif isinstance(node, ast.FunctionDef) and node.name == "_png_decode":
            decoder = node
    if assets is None or decoder is None:
        raise RuntimeError("ASSET_PNG oder _png_decode fehlt in ccm.py")
    namespace = {"base64": base64, "struct": struct, "zlib": zlib}
    module = ast.Module(body=[decoder], type_ignores=[])
    exec(compile(module, str(ROOT / "ccm.py"), "exec"), namespace)
    return assets, namespace["_png_decode"]


class EmbeddedAssetTests(unittest.TestCase):
    def test_base85_and_raw_png_decode_to_same_pixels(self):
        assets, decode = load_embedded_decoder()
        expected_sizes = {
            "landschaft_endlos": (612, 270),
            "baum_kachel": (1526, 110),
            "hintergrund_kachel": (966, 61),
            "vordergrund_kachel": (1097, 116),
        }
        self.assertEqual(set(assets), set(expected_sizes))
        for name, size in expected_sizes.items():
            with self.subTest(asset=name):
                encoded = assets[name]
                self.assertIsInstance(encoded, str)
                raw = base64.b85decode(encoded.encode("ascii"))
                self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
                from_text = decode(encoded)
                from_bytes = decode(raw)
                self.assertEqual(from_text, from_bytes)
                self.assertEqual((len(from_text[0]), len(from_text)), size)


if __name__ == "__main__":
    unittest.main()
