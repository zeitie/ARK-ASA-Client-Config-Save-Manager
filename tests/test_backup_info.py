import io
import json
import os
import struct
import sys
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import ccm_sections                                       # noqa: E402

bi = ccm_sections.load_ccm_backup_info()


def fstring(value: str, wide: bool = False) -> bytes:
    if wide:
        raw = value.encode("utf-16le") + b"\0\0"
        return struct.pack("<i", -(len(raw) // 2)) + raw
    raw = value.encode("utf-8") + b"\0"
    return struct.pack("<i", len(raw)) + raw


def player_property(name: str, wide: bool = False) -> bytes:
    # Wie in den untersuchten ARK-Dateien: neun Metadaten-Bytes vor dem Wert.
    return fstring("PlayerName") + fstring("StrProperty") + b"\0" * 9 + fstring(name, wide)


class SmallChunks:
    def __init__(self, data: bytes, size: int = 7):
        self.stream = io.BytesIO(data)
        self.size = size

    def read(self, _size=-1):
        return self.stream.read(self.size)


class LocalBackupTests(unittest.TestCase):
    def test_player_fstrings_utf8_utf16_and_chunk_boundaries(self):
        data = b"prefix" + player_property("Alice") + b"middle" + player_property("Jörg", True)
        self.assertEqual(bi.player_names_in_bytes(data), {"Alice", "Jörg"})
        self.assertEqual(bi.player_names_in_stream(SmallChunks(data)), {"Alice", "Jörg"})

    def test_zip_preview_uses_current_config_and_deduplicates_maps(self):
        ini = """ActiveMods=951148, 928548
ActiveMods~alt=999999
[Player.Info]
PlayedMaps=TheIsland_WP
PlayedMaps=Dragontopia_WP
PlayedMaps=gigarkisland_WP
LastMapPlayed=Dragontopia_WP
agreedToTerms=(("IniUser", 2025.01.02-03.04.05))
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "backup.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("Config/Windows/GameUserSettings.ini", ini)
                archive.writestr("Config/GameUserSettings.ini", "ActiveMods=999999\n")
                archive.writestr("Config/Windows~bkp/GameUserSettings.ini",
                                 "ActiveMods=999999\n")
                archive.writestr("SavedArksLocal/TheIsland_WP/TheIsland_WP.ark",
                                 player_property("Alice"))
                archive.writestr("SavedArksLocal/Dragontopia_WP/Dragontopia_WP.ark",
                                 player_property("Bob"))
                archive.writestr("SavedArksLocal/Astraeos_WP/Astraeos_WP_0000.arkbak", b"")
                archive.writestr("SavedArksLocal/gigarkislands/gigarkisland_WP.ark",
                                 player_property("Alice"))
            info = bi.read_backup_info(path)

        self.assertEqual(info.mod_ids, (951148, 928548))
        self.assertEqual(info.config_source, "Config/Windows/GameUserSettings.ini")
        self.assertEqual(set(info.players), {"Alice", "Bob", "IniUser"})
        self.assertEqual({bi.map_key(m.internal) for m in info.maps},
                         {"theisland", "dragontopia", "astraeos", "gigarkisland"})
        last = [m for m in info.maps if m.last_played]
        self.assertEqual(len(last), 1)
        self.assertEqual(last[0].name, "Dragontopia")
        self.assertEqual(bi.map_display_name("TheIsland_WP"), "The Island")
        self.assertEqual(bi.map_display_name("LostColony_WP"), "Lost Colony")

    def test_savegames_maps_are_scanned_separately(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "backup.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("SaveGames/TheIsland_WP.ark", player_property("IslandUser"))
                archive.writestr("SaveGames/Ragnarok_WP.ark", player_property("RagUser"))
            info = bi.read_backup_info(path)
        self.assertEqual(set(info.players), {"IslandUser", "RagUser"})
        self.assertEqual({bi.map_key(m.internal) for m in info.maps},
                         {"theisland", "ragnarok"})


class OnlineModTests(unittest.TestCase):
    def sample_raw(self):
        return {
            "id": 951148,
            "title": "Ark-Nucleus",
            "summary": "A &amp; B <script>ignored()</script>",
            "members": [{"username": "SamKO_ARK"}, {"username": "CoAuthor"}],
            "created_at": "2024-03-18T09:29:00.847Z",
            "thumbnail": "https://example.invalid/mod.png",
            "urls": {"curseforge": "https://example.invalid/mod"},
            "categories": ["General"],
            "files": [
                {"uploaded_at": "2025-01-01T00:00:00Z"},
                {"uploaded_at": "2026-02-03T00:00:00Z"},
            ],
            "download": {"version": "1.0", "uploaded_at": "2026-02-03T00:00:00Z"},
        }

    def test_normalize_mod(self):
        info = bi.normalize_mod(951148, self.sample_raw())
        self.assertEqual(info.title, "Ark-Nucleus")
        self.assertEqual(info.creator, "SamKO_ARK, CoAuthor")
        self.assertEqual(info.description, "A & B")
        self.assertEqual(info.updated_at, "2026-02-03T00:00:00Z")
        self.assertEqual(bi.format_date(info.created_at), "18.03.2024")
        self.assertEqual(bi.format_date(info.updated_at), "03.02.2026")
        self.assertEqual(info.version, "1.0")

    def test_cache_and_offline_fallback(self):
        calls = []

        def opener(request, timeout):
            calls.append(request.full_url)
            return io.BytesIO(json.dumps(self.sample_raw()).encode())

        with tempfile.TemporaryDirectory() as directory:
            first = bi.fetch_mod_info(951148, directory, opener=opener)
            second = bi.fetch_mod_info(951148, directory, opener=opener)
            self.assertFalse(first.from_cache)
            self.assertTrue(second.from_cache)
            self.assertEqual(len(calls), 1)

            cache = Path(directory) / "951148.json"
            old = time.time() - bi.CACHE_TTL - 10
            os.utime(cache, (old, old))

            def offline(request, timeout):
                raise urllib.error.URLError("offline")

            fallback = bi.fetch_mod_info(951148, directory, opener=offline)
            self.assertEqual(fallback.title, "Ark-Nucleus")
            self.assertIn("Offline", fallback.warning)

    def test_icon_ttl_applies_to_cached_metadata(self):
        old_icon = b"\x89PNG\r\n\x1a\nold"
        new_icon = b"\x89PNG\r\n\x1a\nnew"
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory) / "951148.icon"
            cache.write_bytes(old_icon)
            old = time.time() - bi.ICON_CACHE_TTL - 10
            os.utime(cache, (old, old))
            info = bi.ModInfo(id=951148, title="Test", from_cache=True,
                              thumbnail="https://example.invalid/icon.png")
            calls = []

            def opener(request, timeout):
                calls.append(request.full_url)
                return io.BytesIO(new_icon)

            self.assertEqual(bi.fetch_mod_icon(info, directory, opener=opener), new_icon)
            self.assertEqual(len(calls), 1)

            info.offline = True
            cache.write_bytes(old_icon)

            def offline(request, timeout):
                raise urllib.error.URLError("offline")

            self.assertEqual(bi.fetch_mod_icon(info, directory, opener=offline), old_icon)

    def test_error_without_cache_keeps_id_and_search_link(self):
        def offline(request, timeout):
            raise urllib.error.URLError("offline")

        info = bi.fetch_mod_info(123, None, opener=offline)
        self.assertEqual(info.id, 123)
        self.assertIn("offline", info.error)
        self.assertIn("search=123", info.url)


if __name__ == "__main__":
    unittest.main()
