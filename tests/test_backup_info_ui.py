import io
import os
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import ccm_sections                                       # noqa: E402

# Beide Abschnitte liegen nach der Integration in ccm.py in EINEM Namespace
_ccm = ccm_sections.load_ccm_backup_info()
bi = _ccm
ui = _ccm


class DummyThread:
    def __init__(self, *args, **kwargs):
        pass

    def start(self):
        pass


@unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"),
                     "Tk-Display erforderlich")
class BackupInfoUiTests(unittest.TestCase):
    def setUp(self):
        self.original_thread = ui.threading.Thread
        ui.threading.Thread = DummyThread       # kein Worker für direkte UI-Tests
        self.root = tk.Tk()
        self.root.withdraw()
        self.temp = tempfile.TemporaryDirectory()
        self.dialog = ui.BackupInfoDialog(
            self.root, Path(self.temp.name) / "test.zip")

    def tearDown(self):
        if not self.dialog.closed:
            self.dialog.close()
        self.root.destroy()
        self.temp.cleanup()
        ui.threading.Thread = self.original_thread

    def test_icon_label_requests_full_image_width(self):
        image_bytes = io.BytesIO()
        Image.new("RGB", (256, 256), (20, 120, 220)).save(image_bytes, "PNG")
        self.dialog._build_mod_rows((951148,))
        info = bi.ModInfo(id=951148, title="Icon-Test",
                          icon_data=image_bytes.getvalue())
        self.dialog._show_mod(info)
        self.root.update_idletasks()

        label = self.dialog.rows[951148]["icon"]
        self.assertGreaterEqual(label.winfo_reqwidth(), 64)
        self.assertGreaterEqual(label.winfo_reqheight(), 64)
        self.assertEqual(self.dialog.images[951148][1].width(), 64)
        self.assertEqual(self.dialog.images[951148][1].height(), 64)

    def test_notebook_uses_main_window_color_scheme(self):
        style = ttk.Style(self.root)
        tab = "BackupInfo.TNotebook.Tab"
        self.assertEqual(self.dialog.notebook.cget("style"), "BackupInfo.TNotebook")
        self.assertEqual(style.lookup("BackupInfo.TNotebook", "background"), ui.BG)
        self.assertEqual(style.lookup(tab, "background"), ui.PANEL2)
        self.assertEqual(style.lookup(tab, "foreground"), ui.TEXT)
        self.assertEqual(style.lookup(tab, "background", ("selected",)), ui.ACCENT)
        self.assertEqual(style.lookup(tab, "foreground", ("selected",)), ui.ON_ACCENT)
        self.assertEqual(style.lookup(tab, "background", ("active",)), ui.ACCENT_HOV)
        self.assertEqual(style.lookup(tab, "foreground", ("active",)), ui.ON_ACCENT)


if __name__ == "__main__":
    unittest.main()
