"""
ARK ASA - Client Configuration Manager (CCM)
==============================================

Autor: zeitie (Idee, Konzept, Grafiken), KI + PI-Agent + vscode [Qwen3.8 27B, DeepSeek4.1 Flash 1017] (GUI, Python-Skript, GitHub-Integration)
Datum: 2025-04-05
Beschreibung:
    Ein Python-basiertes GUI-Werkzeug zur Verwaltung von ARK Survival Ascended (ARK ASA) 
    Client-Konfigurationen. Ermöglicht sichere Speicherung und Wiederherstellung von 
    Spielständen, Konfigurationen, Maps und Mod-Settings über eine grafische Oberfläche.

Funktionen:
    - Sichern von ARK-Clientdateien (Maps, Konfigurationen, Charaktere, SaveGames, etc.)
    - Wiederherstellen von Sicherungen in das ARK-ShooterGame-Verzeichnis
    - Automatisches Speichern bei Client-Beendigung (nur nach Benutzerbestätigung)
    - GUI mit Echtzeit-Monitoring (CPU, RAM) des ARK-Clients
    - Verwaltung mehrerer benannter Sicherungen (CCM-SAVES)
    - Starten/Stoppen und Überwachen des ARK-Clients (ArkAscended.exe)

Verzeichnisstruktur:
    CCM-Hauptverzeichnis/
    ├── ccm.py               # Hauptprogramm (Windows und Linux)
    ├── ccm.bat              # Startskript (Windows)
    ├── ccm.sh               # Startskript (Linux, nutzt .venv)
    ├── ccm.ini              # Konfiguration für BEIDE Systeme (siehe [SETUP])
    ├── saves/               # CCM-Sicherungen (ZIP), relativ zum Skript
    └── .venv/               # optional: virtuelle Python-Umgebung (Linux)

Voraussetzungen:
    - Python 3.8+ (empfohlen 3.11+), tkinter inklusive
    - pip install psutil
    - Windows: ccm.bat starten (setzt das Arbeitsverzeichnis korrekt)
    - Linux:   ./ccm.sh  oder  python3 ccm.py

ARK-ShooterGame-Verzeichnis:
    ShooterGame/
    ├── Binaries/Win64/ArkAscended.exe     → ARK-Client (ArkAscended.exe)
    └── Saved/                             → Spielstände und Konfigurationen
        ├── Config/                        → Konfigurationsdateien
        ├── DinoExports/                   → Exportierte Dinos
        ├── LocalProfiles/                 → Benutzerprofile
        ├── SavedArksLocal/                → Maps und Charakterdaten
        │   ├── Astraeos_WP/               → Astraeos Map
        │   ├── Forglar/                   → Forglar Map
        │   └── GameChar.arkcharactersetting   → Charakterdatei
        └── SaveGames/                     → Mod-Daten

Hinweis:
    Dieses Skript ist für den Client-Nutzung konzipiert und nicht für Server-Administration.


🔄 Dieses Skript:
- nutzt `tkinter` für die GUI,
- sichert relevante ARK-Verzeichnisse als ZIP-Datei,
- stellt Sicherungen wieder her,
- startet oder stoppt den ARK-Client,
- zeigt CPU- und RAM-Nutzung des Clients an.
- prüft beim Start, ob Sicherungen vorhanden sind – andernfalls wird eine „Initial“-Sicherung erstellt,
- zeigt alle vorhandenen Sicherungen in einem Dropdown-Menü zur Auswahl,
- überwacht den ARK-Client nach dem Start und bietet eine automatische Sicherung nach Spielende an,
- stellt sicher, dass nur eine Instanz des Programms gleichzeitig läuft (Single-Instance-Lock).
"""

"""
 ┌──────────────────────┬─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
 │ Funktion             │ Änderung                                                                                                                        │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Single-Instance-Lock │ zweite Instanz wird blockiert (msvcrt unter Windows, fcntl unter Linux), Fehlerdialog                                           │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Konfiguration        │ ccm.ini wird mit Defaults geladen, Warnung bei fehlender Datei; neuer [LAUNCH]-Abschnitt (method = steam)                       │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Wiederherstellen     │ Jetzt sicher über Temp-Verzeichnis: ZIP wird zuerst extrahiert, dann Ordner gelöscht und Dateien verschoben; Fehlerdialog bei   │
 │                      │ Fehlern statt abbruchempfindlichem extractall                                                                                   │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ ARK starten          │ Start-Methode per Konfigurationsdatei; steam via steam://rungameid/2399830 (Steam-URI, wie im Linux-Skript); proton/wine →      │
 │                      │ Hinweisdialog „nur Linux“                                                                                                       │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ AutoSave             │ Thread-sicher: Dialog wird über root.after(0, ...) im Haupt-Thread gezeigt (verhindert Tk-Crash aus dem Monitoring-Thread)      │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Header-Animation     │ Fünf Ebenen: Berge (2x, 3 px/s), hintere Vegetation (4,8 px/s), mittlere Vegetation (5,8 px/s), Dinos,                          │
 │                      │ Vordergrundflora (2x, 11 px/s, vor den Dinos); Dinos laufen zufällig von links oder rechts ein (Tempo: Bronto <                 │
 │                      │ Triceratops < Stego < T-Rex < Ptera, Ptera fliegt auf Baumwipfelhöhe); je zwei Phasen, Anzeige in 2x (Bronto                    │
 │                      │ 48 x 48, Triceratops/Stego 54 x 38, T-Rex/Ptera 48 x 36); Grundlinie = Unterkante der Unterzeile (16 px Abstand)                │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Sprite-Daten         │ In ccm.py gepackt (3 Bit je Pixel + eigene RGB-Palette mit max. 7 Farben, zlib + Base85); PNG-Export/-Import                    │
 │                      │ mit tools/sprites.py, bearbeiten im Zeichenprogramm und zurückpacken                                                            │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ GUI                  │ Modernes Dark Theme mit Karten-Layout (Neue Sicherung / Vorhandene Sicherungen / ARK Client), Header, selbst erzeugte PNG-Icons │
 │                      │ (ohne externe Dateien)                                                                                                          │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Dropdown-Logik       │ Auswahl ersetzt das Datum durch heutig, setzt #N auf #1 zurück und erhöht den Zähler, falls der Name existiert                  │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Ressourcen-Anzeige   │ Farbiger Lauf-Indikator (●/○), Liste sortiert, Fehlerbehandlung                                                                 │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Kleineres            │ name.strip() beim Sichern, ARK_FILES-Konstante, create_initial_backup prüft Verzeichnis-Existenz.                               │
 |                      | ccm.ini um [LAUNCH] method = steam ergänzt.                                                                                     |
 └──────────────────────┴─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

"""



import os
import sys
import re
import json
import math
import struct
import time
import queue
import base64
import zlib
import shutil
import zipfile
import threading
import webbrowser
import urllib.error
import urllib.parse
import urllib.request
import psutil
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
from zipfile import BadZipFile, ZipFile, ZipInfo
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Iterable
import subprocess
import configparser
import datetime
import platform
import random

# ---------------------------------------------------------
# Single-Instance-Schutz
# ---------------------------------------------------------
class _NoLock:
    """Platzhalter, wenn die Sperrdatei nicht nutzbar ist (Programm läuft trotzdem)."""


_NO_LOCK = _NoLock()


def _lock_file_path():
    """Sperrdatei plattformgerecht ablegen (Windows: %LOCALAPPDATA%)."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ark-ccm", "ccm.lock")
    return os.path.join(os.path.expanduser("~"), ".local", "state", "ark-ccm", "ccm.lock")


def _acquire_single_instance_lock():
    lock_file = _lock_file_path()
    fh = None
    try:
        os.makedirs(os.path.dirname(lock_file), exist_ok=True)
        # Kein "w" (Truncate scheitert unter Windows an der Byte-0-Sperre der
        # ersten Instanz) und kein "a+" (Append ignoriert seek(0)).
        fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o644)
        fh = os.fdopen(fd, "r+")
        fh.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        if fh is not None:
            try:
                fh.close()
            except OSError:
                pass
            return None                 # Sperre belegt -> zweite Instanz
        # Sperrverzeichnis nicht beschreibbar: ohne Schutz weiterlaufen,
        # statt den Start zu verweigern.
        print(f"Warnung: Sperrdatei nicht nutzbar ({e}) - kein Single-Instance-Schutz.", file=sys.stderr)
        return _NO_LOCK

    try:                                # PID nur notieren, Sperre bleibt bestehen
        fh.seek(0)
        fh.write(f"{os.getpid()}\n")
        fh.truncate()
        fh.flush()
    except OSError:
        pass
    return fh


def _show_already_running_error():
    try:
        tmp = tk.Tk()
        tmp.withdraw()
        messagebox.showerror(
            "ARK CCM",
            "ARK CCM läuft bereits.\nEs kann nur eine Instanz gleichzeitig geöffnet werden."
        )
        tmp.destroy()
    except tk.TclError:
        print("ARK CCM läuft bereits - zweite Instanz wird nicht gestartet.", file=sys.stderr)


_ccm_lock = _acquire_single_instance_lock()
if _ccm_lock is None:
    _show_already_running_error()
    sys.exit(1)

# ---------------------------------------------------------
# Konfiguration laden
# ---------------------------------------------------------
# Basisverzeichnis = Verzeichnis des Skripts (nicht das aktuelle Arbeitsverzeichnis).
# Doppelklick/Shortcut kann unter Windows cwd=C:\Windows\System32 setzen.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# interpolation=None: '%' muss literal bleiben, sonst wirft '%LOCALAPPDATA%'
# eine InterpolationSyntaxError und der Pfad faellt still auf den Default zurueck.
# inline_comment_prefixes: erlaubt "method = steam   ; Kommentar"
config = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";", "#"))
config_file = os.path.join(BASE_DIR, 'ccm.ini')
if not config.read(config_file, encoding='utf-8'):
    print(f"Warnung: Konfigurationsdatei '{config_file}' nicht gefunden oder leer.", file=sys.stderr)

IS_WINDOWS = (os.name == "nt")

if IS_WINDOWS:
    DEFAULT_SHOOTER_GAME = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.join(os.path.expanduser("~"), "AppData", "Local")),
        "ShooterGame"
    )
else:
    DEFAULT_SHOOTER_GAME = os.path.join(
        os.path.expanduser("~/.steam/steam/steamapps/common"),
        "ARK Survival Ascended", "ShooterGame"
    )

DEFAULT_INITIAL_SAVE = "Initial"
DEFAULT_LAUNCH_METHOD = "steam"


def _cfg_str(section, key, default=""):
    """Liest einen String aus der INI, ~ und Umgebungsvariablen werden aufgeloest.

    Wichtig fuer den plattformuebergreifenden Betrieb: %LOCALAPPDATA% (Windows)
    und $HOME / ~ (Linux) funktionieren damit in beiden Betriebssystemen.
    """
    try:
        val = config.get(section, key, fallback=default).strip()
    except Exception:
        return default
    return val


# %VAR% (Windows-Schreibweise), ${VAR} und $VAR (Unix) - bewusst plattform-
# unabhaengig, weil os.path.expandvars '%VAR%' nur unter Windows kennt.
_VAR_RE = re.compile(r'%([A-Za-z_][A-Za-z0-9_]*)%'      # %LOCALAPPDATA%
                     r'|\$\{([A-Za-z_][A-Za-z0-9_]*)\}'   # ${HOME}
                     r'|\$([A-Za-z_][A-Za-z0-9_]*)')     # $HOME


def _expand_path(val):
    """Loest ~, $VAR, ${VAR} und %VAR% auf (unbekannte Variablen bleiben stehen)."""
    def repl(mo):
        name = mo.group(1) or mo.group(2) or mo.group(3)
        return os.environ.get(name, mo.group(0))
    return os.path.expanduser(_VAR_RE.sub(repl, val))


def _cfg_path(section, *keys):
    """Erster gesetzter Schluessel gewinnt; Pfad wird expandiert."""
    for key in keys:
        val = _cfg_str(section, key)
        if val:
            return _expand_path(val)
    return None


# --- ShooterGame: plattformspezifischer Schluessel, ShooterGame als Legacy-Alias ---
_PREF_KEYS = ("ShooterGame_Win", "ShooterGame") if IS_WINDOWS else ("ShooterGame_Linux", "ShooterGame")
_ALT_KEYS = ("ShooterGame_Linux", "ShooterGame") if IS_WINDOWS else ("ShooterGame_Win", "ShooterGame")

SHOOTER_GAME = _cfg_path('SETUP', *_PREF_KEYS) or DEFAULT_SHOOTER_GAME

if not os.path.isdir(os.path.join(SHOOTER_GAME, 'Saved')):
    # Fallback: z.B. Wine/Proton-Setup, in dem der "andere" Pfad gueltig ist
    _other = _cfg_path('SETUP', *_ALT_KEYS)
    if _other and os.path.isdir(os.path.join(_other, 'Saved')):
        SHOOTER_GAME = _other
    else:
        print(f"Warnung: '{os.path.join(SHOOTER_GAME, 'Saved')}' nicht gefunden.", file=sys.stderr)

INITIAL_SAVE = _cfg_str('SAVES', 'initial', DEFAULT_INITIAL_SAVE) or DEFAULT_INITIAL_SAVE
if INITIAL_SAVE.lower().endswith('.zip'):
    INITIAL_SAVE = INITIAL_SAVE[:-4]        # verhindert "initial.zip.zip"

LAUNCH_METHOD = _cfg_str('LAUNCH', 'method', DEFAULT_LAUNCH_METHOD) or DEFAULT_LAUNCH_METHOD
WINE_PREFIX = _cfg_path('LAUNCH', 'wine_prefix') or "~/.wine"
WINE_PREFIX = os.path.expanduser(WINE_PREFIX)

ARK_FILES = ['Config', 'DinoExports', 'LocalProfiles', 'SavedArksLocal', 'SaveGames']

_saves_cfg = _cfg_path('SAVES', 'dir') or 'saves'
SAVES_DIR = _saves_cfg if os.path.isabs(_saves_cfg) else os.path.join(BASE_DIR, _saves_cfg)
BACKUP_INFO_CACHE = os.path.join(os.path.dirname(_lock_file_path()), "backup-info-cache")

# AutoSave-Watcher: erkennt ARK-Start/-Ende per psutil-Polling. Ein Prozess-
# Handle gibt es beim Steam-URI-Start nicht, deshalb kein subprocess.wait().
_ark_was_running = False
_autosave_offered = False


# ---------------------------------------------------------
# Hilfsfunktion: automatisches Nummerieren
# ---------------------------------------------------------
def auto_number_name(base_name):
    """Erzeugt automatisch den nächsten freien Namen."""
    counter = 1
    while True:
        candidate = base_name if counter == 1 else f"{base_name} ({counter})"
        if not os.path.exists(os.path.join(SAVES_DIR, f"{candidate}.zip")):
            return candidate
        counter += 1


# ---------------------------------------------------------
# Backup erstellen
# ---------------------------------------------------------
def create_backup(name, validate=True):
    if not name or (validate and len(name.strip()) < 10):
        messagebox.showerror("Ungültiger Name", "Der Name der Sicherung muss mindestens 10 Zeichen lang sein.")
        return

    os.makedirs(SAVES_DIR, exist_ok=True)

    # Automatische Nummerierung, falls Name existiert
    name = auto_number_name(name.strip())

    # Unter Windows kann eine laufende ARK-Instanz Dateien sperren -> Abbruch
    if ark_is_running():
        messagebox.showerror("Fehler", "ARK Client läuft. Bitte beenden Sie ARK, bevor Sie sichern.")
        return

    backup_path = os.path.join(SAVES_DIR, f"{name}.zip")
    saved_path = os.path.join(SHOOTER_GAME, 'Saved')

    if not os.path.isdir(saved_path):
        messagebox.showerror("Fehler", f"Verzeichnis nicht gefunden:\n{saved_path}")
        return

    try:
        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for folder in ARK_FILES:
                full_path = os.path.join(saved_path, folder)
                if os.path.exists(full_path):
                    for root_dir, _, files in os.walk(full_path):
                        for file in files:
                            abs_path = os.path.join(root_dir, file)
                            rel_path = os.path.relpath(abs_path, saved_path)
                            # ZIP-Spezifikation verlangt '/', os.path.relpath liefert
                            # unter Windows '\' -> sonst unter Linux nicht entpackbar
                            arcname = rel_path.replace(os.sep, '/')
                            zipf.write(abs_path, arcname=arcname)
    except (OSError, zipfile.BadZipFile) as e:
        try:
            os.remove(backup_path)
        except OSError:
            pass
        messagebox.showerror("Sicherung fehlgeschlagen", f"Fehler:\n{e}")
        return

    update_backup_list()
    show_info("Sicherung", f"Sicherung '{name}' wurde erfolgreich erstellt.")

# ---------------------------------------------------------
# Sicherung duplizieren
# ---------------------------------------------------------
def duplicate_backup():
    selected = backup_var.get()
    if not selected:
        messagebox.showerror("Fehler", "Bitte eine Sicherung auswählen.")
        return

    src = os.path.join(SAVES_DIR, f"{selected}.zip")

    if not os.path.exists(src):
        messagebox.showerror("Fehler", "Sicherung nicht gefunden.")
        return

    # Neuen Namen erzeugen
    new_name = auto_number_name(f"{selected} (Copy)")
    dst = os.path.join(SAVES_DIR, f"{new_name}.zip")

    shutil.copy(src, dst)
    update_backup_list()
    show_info("Dupliziert", f"Sicherung wurde dupliziert als:\n{new_name}")


# ---------------------------------------------------------
# Backup wiederherstellen (sicher über Temp-Verzeichnis)
# ---------------------------------------------------------
def restore_backup(name):
    if not name:
        messagebox.showerror("Fehler", "Bitte eine Sicherung auswählen.")
        return

    backup_path = os.path.join(SAVES_DIR, f"{name}.zip")
    if not os.path.exists(backup_path):
        messagebox.showerror("Fehler", "Sicherung nicht gefunden.")
        return

    # Prüfen ob ARK läuft
    if ark_is_running():
        messagebox.showerror("Fehler", "ARK Client läuft. Bitte beenden.")
        return

    saved_path = os.path.join(SHOOTER_GAME, 'Saved')

    import tempfile
    tmp_dir = tempfile.mkdtemp(prefix="ccm_restore_")
    try:
        with zipfile.ZipFile(backup_path, 'r') as zipf:
            # Nicht extractall(): Sicherungen, die unter Windows erstellt wurden,
            # enthalten '\' als Trenner und wuerden unter Linux als eine flache
            # Datei entpackt. Beim Entpacken vereinheitlichen (+ Traversal-Schutz).
            base_tmp = os.path.abspath(tmp_dir)
            for member in zipf.infolist():
                if member.is_dir():
                    continue
                parts = [p for p in member.filename.replace('\\', '/').split('/')
                         if p not in ('', '.', '..')]
                if not parts:
                    continue
                target = os.path.join(base_tmp, *parts)
                if not os.path.abspath(target).startswith(base_tmp + os.sep):
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with zipf.open(member) as src, open(target, 'wb') as dst:
                    shutil.copyfileobj(src, dst)
        os.makedirs(saved_path, exist_ok=True)
        for folder in ARK_FILES:
            full_path = os.path.join(saved_path, folder)
            if os.path.exists(full_path):
                shutil.rmtree(full_path, ignore_errors=True)
        for item in os.listdir(tmp_dir):
            src_item = os.path.join(tmp_dir, item)
            dst_item = os.path.join(saved_path, item)
            if os.path.isdir(src_item):
                if os.path.exists(dst_item):
                    shutil.rmtree(dst_item, ignore_errors=True)
                shutil.move(src_item, dst_item)
            else:
                shutil.move(src_item, dst_item)
        show_info("Wiederherstellung", f"Sicherung '{name}' wurde wiederhergestellt.")
    except Exception as e:
        messagebox.showerror("Wiederherstellung fehlgeschlagen", f"Fehler:\n{e}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------------------------------------------------
# Initiale Sicherung
# ---------------------------------------------------------
def create_initial_backup():
    if os.path.isdir(SAVES_DIR) and not os.listdir(SAVES_DIR):
        if ark_is_running():
            # Beim Start nicht mit Fehlerdialog belästigen - später sichern
            print("Hinweis: ARK läuft, Erst-Sicherung wird übersprungen.", file=sys.stderr)
            return
        # validate=False: der Name kommt aus ccm.ini, nicht aus dem Eingabefeld
        create_backup(INITIAL_SAVE, validate=False)


# ---------------------------------------------------------
# ARK starten
# ---------------------------------------------------------
def _launch_via_steam_uri():
    try:
        if not IS_WINDOWS:
            subprocess.Popen(["xdg-open", "steam://rungameid/2399830"], start_new_session=True)
        else:
            os.startfile("steam://rungameid/2399830")
        return True
    except Exception as e:
        messagebox.showerror("Fehler", f"Steam-Start fehlgeschlagen:\n{e}")
        return False


def _ark_client_exe():
    """ArkAscended.exe suchen: erst im konfigurierten ShooterGame, dann Wine-Prefix."""
    direct = os.path.join(SHOOTER_GAME, "Binaries", "Win64", "ArkAscended.exe")
    if os.path.isfile(direct):
        return direct
    for base in ("Program Files", "Program Files (x86)"):
        candidate = os.path.join(WINE_PREFIX, "drive_c", base, "Steam", "steamapps",
                                 "common", "ARK", "ShooterGame", "Binaries", "Win64",
                                 "ArkAscended.exe")
        if os.path.isfile(candidate):
            return candidate
    return None


def _find_proton():
    """Neueste gefundene Proton-Version liefern."""
    steam_roots = [os.path.expanduser("~/.steam/steam"),
                   os.path.expanduser("~/.local/share/Steam")]
    proton_dirs = []
    for root_dir in steam_roots:
        proton_dirs.append(os.path.join(root_dir, "compatibilitytools.d", "proton_"))
        proton_dirs.append(os.path.join(root_dir, "steamapps", "common", "Proton"))
    for proton_dir in proton_dirs:
        if not os.path.isdir(proton_dir):
            continue
        try:
            for subdir in sorted(os.listdir(proton_dir), reverse=True):
                candidate = os.path.join(proton_dir, subdir, "proton")
                if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                    return candidate
        except OSError:
            continue
    return None


def _launch_via_proton():
    if IS_WINDOWS:
        messagebox.showerror("Fehler", "Die Launch-Methode 'proton' wird nur unter Linux unterstützt.")
        return False
    proton_exe = _find_proton()
    if not proton_exe:
        messagebox.showerror("Fehler", "Proton nicht gefunden.\nBitte Steam Play aktivieren.")
        return False
    exe = _ark_client_exe()
    if not exe:
        messagebox.showerror("Fehler", f"ArkAscended.exe nicht gefunden.\nBitte 'ShooterGame_Linux' in ccm.ini prüfen:\n{SHOOTER_GAME}")
        return False

    steam_root = os.path.expanduser("~/.steam/steam")
    if not os.path.isdir(steam_root):
        steam_root = os.path.expanduser("~/.local/share/Steam")
    env = os.environ.copy()
    env["STEAM_COMPAT_CLIENT_INSTALL_PATH"] = steam_root
    env["STEAM_COMPAT_DATA_PATH"] = os.path.join(steam_root, "steamapps", "compatdata", "2399830")
    env["STEAM_COMPAT_APP_ID"] = "2399830"
    try:
        subprocess.Popen([proton_exe, "run", exe], env=env, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        messagebox.showerror("Fehler", f"Proton-Start fehlgeschlagen:\n{e}")
        return False


def _launch_via_wine():
    if IS_WINDOWS:
        messagebox.showerror("Fehler", "Die Launch-Methode 'wine' wird nur unter Linux unterstützt.")
        return False
    wine_cmd = shutil.which("wine") or shutil.which("wine64")
    if not wine_cmd:
        messagebox.showerror("Fehler", "Wine ist nicht installiert.\nBitte Wine installieren.")
        return False
    exe = _ark_client_exe()
    if not exe:
        messagebox.showerror("Fehler", f"ArkAscended.exe nicht gefunden.\nBitte 'ShooterGame_Linux' und 'wine_prefix' in ccm.ini prüfen.\n{SHOOTER_GAME}")
        return False
    env = os.environ.copy()
    env["WINEPREFIX"] = WINE_PREFIX
    try:
        subprocess.Popen([wine_cmd, exe], env=env, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        messagebox.showerror("Fehler", f"Wine-Start fehlgeschlagen:\n{e}")
        return False


def launch_ark():
    global _autosave_offered

    method = LAUNCH_METHOD.lower().strip()
    if method == "steam":
        success = _launch_via_steam_uri()
    elif method == "proton":
        success = _launch_via_proton()
    elif method == "wine":
        success = _launch_via_wine()
    else:
        messagebox.showerror("Fehler", f"Unbekannte Launch-Methode: '{method}'\nUnterstützt: steam, proton, wine")
        return

    if success:
        # Nach einem Start darf das AutoSave-Angebot wieder ausgelöst werden
        _autosave_offered = False
        show_info("ARK", f"ARK Client wurde über {method.upper()} gestartet.")


# ---------------------------------------------------------
# ARK vollständig beenden (Stop-Button)
# ---------------------------------------------------------
_STOP_GRACE = 6.0     # Sekunden für sauberes Beenden (SIGTERM / WM_CLOSE)
_STOP_FORCE = 4.0     # Sekunden nach hartem Kill, bevor aufgegeben wird


def _still_alive(procs):
    """Noch laufende Prozesse - Zombies gelten als beendet (nicht mehr startbar störend)."""
    alive = []
    for proc in procs:
        try:
            if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                alive.append(proc)
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            alive.append(proc)
    return alive


def _terminate_ark_processes(procs):
    """Erst regulär beenden, dann hart abbrechen.

    psutil bildet das plattformabhängig ab: unter Linux SIGTERM -> SIGKILL,
    unter Windows zweimal TerminateProcess (ein "höfliches" WM_CLOSE bietet
    psutil nicht - bei hängenden Prozessen hilft es ohnehin selten).

    Liefert (beendet, übrig, verweigert).
    """
    pending, denied = [], []
    for proc in procs:
        try:
            # Kurz vor dem Beenden erneut prüfen: schützt vor veralteten
            # Daten und davor, einen fremden Prozess zu beenden.
            info = proc.as_dict(attrs=['name', 'exe', 'cmdline'])
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            denied.append(proc)
            continue

        if not _is_ark_process(info.get('name'), info.get('exe'), info.get('cmdline')):
            print(f"Übersprungen: PID {proc.pid} ist kein ARK-Prozess.", file=sys.stderr)
            continue

        try:
            print(f"Beende PID {proc.pid} ({_proc_label(proc)})", file=sys.stderr)
            proc.terminate()
            pending.append(proc)
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            denied.append(proc)
        except Exception:
            pending.append(proc)

    gone, alive = psutil.wait_procs(pending, timeout=_STOP_GRACE)

    if alive:
        for proc in alive:
            try:
                proc.kill()
            except psutil.NoSuchProcess:
                continue
            except psutil.AccessDenied:
                denied.append(proc)
            except Exception:
                pass
        gone2, alive = psutil.wait_procs(alive, timeout=_STOP_FORCE)
        gone = list(gone) + list(gone2)

    return gone, _still_alive(alive), denied


def _proc_detail(proc):
    """Zeile für den Bestätigungsdialog: PID, Name und Exe-Pfad (gekürzt)."""
    name = _proc_label(proc)
    try:
        exe = proc.exe()
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        exe = ""
    if exe and os.path.basename(exe).lower() != name.lower():
        if len(exe) > 60:
            exe = "…" + exe[-59:]
        return f"  • PID {proc.pid}  {name}  ({exe})"
    return f"  • PID {proc.pid}  {name}"


def stop_ark():
    """Alle ARK-Prozesse beenden - auch Reste, die einen Neustart blockieren."""
    global _ark_was_running, _autosave_offered

    procs = _ark_processes()
    if not procs:
        show_info("ARK beenden", "Es läuft kein ARK-Prozess.")
        return

    detail = "\n".join(_proc_detail(p) for p in procs[:10])
    if len(procs) > 10:
        detail += f"\n  … und {len(procs) - 10} weitere"

    if not messagebox.askyesno(
        "ARK beenden",
        f"{len(procs)} ARK-Prozess(e) gefunden:\n\n{detail}\n\n"
        "Noch nicht gespeicherter Spielfortschritt geht verloren.\n"
        "Alle ARK-Prozesse wirklich beenden?"
    ):
        return

    btn_stop.config(state="disabled")
    btn_launch.config(state="disabled")
    resource_label.config(text="●  Beende ARK …", foreground=AMBER)
    root.update_idletasks()

    try:
        gone, alive, denied = _terminate_ark_processes(procs)
        # Gewolltes Beenden: kein AutoSave-Angebot für dieses "Spielende"
        _ark_was_running = False
        _autosave_offered = True
    finally:
        btn_stop.config(state="normal")
        btn_launch.config(state="normal")

    _set_status_label(*_ark_status())

    if not alive and not denied:
        show_info(
            "ARK beendet",
            f"ARK wurde vollständig beendet ({len(gone)} Prozess(e)).\n\n"
            "Der Client kann jetzt neu gestartet werden."
        )
        return

    lines = [f"  • PID {p.pid}  {_proc_label(p)}" for p in alive]
    lines += [f"  • PID {p.pid}  {_proc_label(p)}  (kein Zugriff)" for p in denied]
    hint = ""
    if denied:
        hint = ("\n\nFehlende Rechte: CCM unter Windows als Administrator starten"
                if IS_WINDOWS else
                "\n\nFehlende Rechte: CCM mit den Rechten des ARK-Benutzers starten")
    messagebox.showerror(
        "ARK läuft weiter",
        f"{len(alive) + len(denied)} Prozess(e) konnten nicht beendet werden:\n\n"
        + "\n".join(lines) + hint
    )


# ---------------------------------------------------------
# Automatische Sicherung nach Spielende
# ---------------------------------------------------------
def _auto_save_name():
    """Backup-Name für AutoSave - erfüllt die Mindestlänge von 10 Zeichen."""
    today = datetime.date.today().strftime("%Y-%m-%d")
    counter = 1
    while True:
        candidate = f"{today} #{counter} AutoSave"
        if not os.path.exists(os.path.join(SAVES_DIR, f"{candidate}.zip")):
            return candidate
        counter += 1


def _offer_autosave():
    answer = messagebox.askyesno("Spiel beendet", "Möchten Sie die aktuelle ARK-Konfiguration sichern?")
    if answer:
        create_backup(_auto_save_name())


def _detect_ark_exit(running):
    """Übergang läuft -> läuft nicht erkennen und AutoSave anbieten."""
    global _ark_was_running, _autosave_offered

    if running:
        _ark_was_running = True
        _autosave_offered = False
    elif _ark_was_running:
        _ark_was_running = False
        if not _autosave_offered:
            _autosave_offered = True
            root.after(1500, _offer_autosave)


# ---------------------------------------------------------
# Systemressourcen anzeigen
# ---------------------------------------------------------
# Namen, unter denen der ARK-Client als Prozess auftritt
_ARK_EXE_NAMES = {"arkascended", "arkascended.exe", "shootergame.exe"}


def _is_ark_process(name, exe, cmdline):
    """Prüft, ob ein Prozess der ARK-Client ist.

    Es zählen nur Prozessname, Exe-Pfad und argv[0]. Grund: Steam-Runtime-
    Wrapper (srt-bwrap, pv-adverb, reaper) übergeben die KOMPLETTE
    Kind-Kommandozeile als eigene Argumente - der ARK-Pfad steht dort also
    mitten in argv. Würde man alle Argumente prüfen, hielte man diese Wrapper
    für ARK und der Stop-Button würde Steam-Infrastruktur beenden.

    Für Proton/Wine genügt der Name: Wine setzt den Prozessnamen auf den
    Windows-Exe-Namen ("ArkAscended.exe").
    """
    def base_of(value):
        return value.replace("\\", "/").rsplit("/", 1)[-1].strip().lower()

    for value in (name, exe):
        base = base_of(value or "")
        if not base:
            continue
        if base in _ARK_EXE_NAMES or "arkascended" in base or base.startswith("shootergame"):
            return True

    if cmdline:
        if base_of(cmdline[0] or "") in _ARK_EXE_NAMES:
            return True

    return False


def _protected_pids():
    """Eigene PID und alle Vorfahren - dürfen niemals beendet werden.

    Sicherheitsnetz: Selbst wenn die Erkennung einmal zu weit greift, kann CCM
    nicht sich selbst oder den Prozess beenden, aus dem es gestartet wurde
    (Shell, Desktop-Starter, Skript).
    """
    protected = {os.getpid()}
    try:
        for parent in psutil.Process().parents():
            protected.add(parent.pid)
    except (psutil.Error, OSError):
        pass
    return protected


def _ark_processes():
    """Alle laufenden ARK-Client-Prozesse liefern, auch Reste im Hintergrund.

    Wird von Statusanzeige, AutoSave-Watcher, Sicherungs-Sperre und dem
    Stop-Button genutzt, damit überall dieselbe Erkennung greift.
    """
    found = []
    protected = _protected_pids()
    for proc in psutil.process_iter(['name', 'exe', 'cmdline']):
        try:
            if proc.pid in protected:
                continue
            if _is_ark_process(proc.info['name'], proc.info['exe'], proc.info['cmdline']):
                found.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        except Exception:
            continue
    return found


def _proc_label(proc):
    """Anzeigename für Dialoge.

    Unter Proton/Wine heißt der ARK-Prozess nicht selten "GameThread" o. ä. -
    dann hilft der Exe-Name aus argv[0] weiter ("ArkAscended.exe").
    """
    try:
        name = proc.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        name = "unbekannt"

    lowered = (name or "").lower()
    if "arkascended" in lowered or "shootergame" in lowered:
        return name

    try:
        cmdline = proc.cmdline()
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        cmdline = []
    if cmdline:
        base = os.path.basename(cmdline[0].replace("\\", "/"))
        if base and base.lower() != lowered:
            return f"{name} ({base})" if name else base

    return name or "unbekannt"


_ark_cpu_procs = {}     # PID -> psutil.Process, hält die cpu_percent-Baseline


def _ark_status():
    """Ein Prozess-Scan: (läuft, CPU%, RAM-MB) über ALLE ARK-Prozesse.

    Zwei Fallen, die hier bewusst umgangen werden:

    1. cpu_percent() ohne vorherigen Aufruf liefert 0.0 %, weil psutil einen
       Referenzpunkt braucht. Die Process-Objekte werden deshalb in
       _ark_cpu_procs gemerkt und wiederverwendet; beim ersten Sehen wird mit
       kurzem Messintervall sofort ein echter Wert ermittelt.
    2. Nicht nur den ersten Treffer auswerten: nach einem Absturz bleiben
       hängende Restprozesse übrig, die (kleinere PID) zuerst gefunden werden
       und 0 % CPU zeigen, während das eigentliche Spiel weiterläuft. Daher
       werden CPU und RAM über alle gefundenen ARK-Prozesse summiert.
    """
    procs = _ark_processes()
    if not procs:
        _ark_cpu_procs.clear()
        return False, 0.0, 0.0

    total_cpu = 0.0
    total_ram = 0.0
    seen = set()

    for proc in procs:
        seen.add(proc.pid)
        try:
            tracked = _ark_cpu_procs.get(proc.pid)
            # Neuer Prozess (oder PID neu vergeben: process_iter liefert dann
            # ein anderes Objekt) -> Referenzpunkt setzen und den bereits
            # gemessenen Wert direkt verwenden.
            if tracked is None or tracked is not proc:
                total_cpu += proc.cpu_percent(interval=0.1)
                _ark_cpu_procs[proc.pid] = proc
            else:
                total_cpu += tracked.cpu_percent(interval=None)
            total_ram += proc.memory_info().rss / (1024 * 1024)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            _ark_cpu_procs.pop(proc.pid, None)
            continue

    for pid in [p for p in _ark_cpu_procs if p not in seen]:
        _ark_cpu_procs.pop(pid, None)

    return True, total_cpu, total_ram


def _fmt_ram(mb):
    """RAM lesbar machen - ARK braucht mehrere GB."""
    if mb >= 1024:
        return f"{mb / 1024:.1f} GB"
    return f"{mb:.0f} MB"


def _set_status_label(running, cpu=0.0, ram=0.0):
    """Statuszeile in der ARK-Client-Karte aktualisieren.

    CPU wird wie in top/htop angezeigt: 100 % = eine volle CPU, auf
    Mehrkernern also auch mehr als 100 %. Der Wert in Klammern ist der Anteil
    an der Gesamtleistung der Maschine.
    """
    if running:
        cores = psutil.cpu_count(logical=True) or 1
        resource_label.config(
            text=(f"●  läuft | CPU: {cpu:.1f}% ({cpu / cores:.1f}% gesamt) "
                  f"| RAM: {_fmt_ram(ram)}"),
            foreground=ACCENT)
    else:
        resource_label.config(text="○  ARK läuft nicht.", foreground=MUTED)


# ---------------------------------------------------------
# Sicherungsverzeichnis öffnen
# ---------------------------------------------------------
def open_save_dir():
    if platform.system() == "Windows":
        os.startfile(SAVES_DIR)
    else:
        subprocess.Popen(["xdg-open", SAVES_DIR])


# ---------------------------------------------------------
# Icon-Erzeugung (PNG, ohne externe Dateien)
# ---------------------------------------------------------
class _IconCanvas:
    def __init__(self, size=24, clear=(0, 0, 0, 0)):
        self.s = size
        self.px = [[clear] * size for _ in range(size)]

    def set(self, x, y, c):
        if 0 <= x < self.s and 0 <= y < self.s:
            self.px[y][x] = c

    def hline(self, x1, x2, y, c):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            self.set(x, y, c)

    def vline(self, x, y1, y2, c):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            self.set(x, y, c)

    def rect(self, x1, y1, x2, y2, c):
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                self.set(x, y, c)

    def rrect(self, x1, y1, x2, y2, r, c):
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                dx = max(x1 + r - x, x - (x2 - r), 0)
                dy = max(y1 + r - y, y - (y2 - r), 0)
                if dx * dx + dy * dy <= r * r:
                    self.set(x, y, c)

    def circle(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.set(x, y, c)

    def tri(self, p1, p2, p3, c):
        (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
        xs = [max(0, min(self.s - 1, int(v))) for v in (x1, x2, x3)]
        ys = [max(0, min(self.s - 1, int(v))) for v in (y1, y2, y3)]
        for y in range(max(0, min(ys)), min(self.s, max(ys) + 1)):
            for x in range(max(0, min(xs)), min(self.s, max(xs) + 1)):
                def sign(ax, ay, bx, by):
                    return (x - bx) * (ay - by) - (ax - bx) * (y - by)
                d1 = sign(x1, y1, x2, y2)
                d2 = sign(x2, y2, x3, y3)
                d3 = sign(x3, y3, x1, y1)
                has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
                has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
                if not (has_neg and has_pos):
                    self.set(x, y, c)

    def arc(self, cx, cy, r, a0, a1, width, c):
        for a in range(int(min(a0, a1)), int(max(a0, a1))):
            rad = math.radians(a)
            for t in range(int(width * 2) + 1):
                rr = r - width / 2 + t * (width / int(width * 2) / 1)
                x = int(round(cx + rr * math.cos(rad)))
                y = int(round(cy + rr * math.sin(rad)))
                self.set(x, y, c)


def _png_pixels(px):
    """RGBA-Pixelmatrix -> PNG-Bytes (beliebige Groesse)."""
    h, w = len(px), len(px[0])

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(
        b"\x00" + b"".join(struct.pack("4B", *p) for p in row) for row in px
    )
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


def _png_bytes(canvas):
    return _png_pixels(canvas.px)


def _load_png_px(path):
    """PNG-Datei als RGBA-Pixelmatrix lesen (stdlib, unkomprimierte Zeilen).

    Unterstuetzt die in den Assets vorkommenden Varianten: 8 Bit, Truecolor
    und Truecolor+Alpha, Filter 0-4.
    """
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"kein PNG: {path}")
    pos, w, h, idat, ct = 8, None, None, bytearray(), None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ct = struct.unpack(">IIBB", body[:10])
        elif tag == b"IDAT":
            idat += body
        pos += 12 + ln
    if depth != 8 or ct not in (2, 6):
        raise ValueError(f"nicht unterstuetztes PNG-Format: {path}")
    bpp = 4 if ct == 6 else 3
    raw = zlib.decompress(bytes(idat))
    stride = w * bpp
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        flt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if flt == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif flt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif flt == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif flt == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        rows.append(bytes(line))
    if bpp == 3:                      # auf RGBA ergänzen
        rows = [b"".join(row[x:x + 3] + b"\xff" for x in range(0, stride, 3))
                for row in rows]
    return [tuple(row[x:x + 4] for x in range(0, w * 4, 4)) for row in rows]


def _scale_to_width(px, width):
    """Pixelmatrix per Nearest Neighbour auf `width` skalieren (Hoehe proportional).

    Horizontal zyklisch gemappt: ein nahtloses Quelldatum bleibt nahtlos.
    """
    h, w = len(px), len(px[0])
    nh = max(1, round(h * width / w))
    return [[px[y * h // nh][round(x * w / width) % w] for x in range(width)]
            for y in range(nh)]


def _make_seamless(px, blend):
    """Kachel durch Kreuzblende am Nahtbereich nahtlos machen.

    Die letzten `blend` Spalten des Quellbilds werden mit den jeweils
    `blend` Spalten weiter links ueberblendet; die rechte Kante des
    Ergebnisses geht dadurch direkt in die linke ueber (benachbarte
    Spalten des Quelldatums treffen aufeinander).
    """
    w = len(px[0])
    if blend <= 0 or 2 * blend >= w:
        return px
    w2 = w - blend
    out = []
    for row in px:
        new = list(row[:w2])
        for u in range(blend):
            x = w2 - blend + u
            new[x] = _lerp_px(row[x], row[x + blend], (u + 1) / blend)
        out.append(new)
    return out


def _hex(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def _build_icon(kind, color):
    c = _hex(color)
    bg = (0, 0, 0, 0)
    cv = _IconCanvas(24, bg)
    if kind == "save":
        cv.rrect(4, 4, 19, 19, 3, c)
        cv.rect(7, 5, 16, 9, bg)
        cv.circle(12, 15, 3, bg)
    elif kind == "folder":
        cv.rrect(3, 5, 11, 10, 2, c)
        cv.rrect(3, 8, 20, 19, 2, c)
    elif kind == "restore":
        cv.arc(12, 13, 6.5, 60, 300, 2.5, c)
        a = math.radians(300)
        px, py = 12 + 6.5 * math.cos(a), 13 + 6.5 * math.sin(a)
        dx, dy = -math.sin(a), math.cos(a)
        tip = (px + 7 * dx, py + 7 * dy)
        b1 = (px - 4.0 * dy, py + 4.0 * dx)
        b2 = (px + 4.0 * dy, py - 4.0 * dx)
        cv.tri(tip, b1, b2, c)
    elif kind == "copy":
        cv.rrect(3, 3, 13, 13, 2, c)
        cv.rect(11, 11, 15, 15, bg)
        cv.rrect(13, 13, 21, 21, 2, c)
    elif kind == "play":
        cv.tri((7, 5), (7, 19), (19, 12), c)
    elif kind == "stop":
        cv.rrect(5, 5, 18, 18, 3, c)
        cv.rect(9, 9, 14, 14, bg)
    return _png_bytes(cv)


# ---------------------------------------------------------
# GUI (modernisiert mit ttk, Dark Theme + Icons)
# ---------------------------------------------------------
BG, PANEL, PANEL2, ENTRY_BG, BORDER, TEXT, MUTED = "#141a17", "#1d2420", "#28322c", "#101512", "#33403a", "#e6efe8", "#8fa196"
ACCENT, ACCENT_HOV, ACCENT_PRS, ACCENT_DARK, AMBER, ON_ACCENT = "#8bc34a", "#9ad45c", "#79ad41", "#4c6b30", "#e0b34d", "#10190c"
DANGER = "#e0574d"
_FONT = "Segoe UI" if platform.system() == "Windows" else "DejaVu Sans"


def F(size, bold=False):
    return (_FONT, size, "bold" if bold else "normal")


if IS_WINDOWS:
    # High-DPI: sonst skaliert Tk unter Windows unscharf/zu klein
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

root = tk.Tk()
root.title("ARK ASA - Client Configuration Manager (CCM)")
root.configure(bg=BG)
root.resizable(False, False)

style = ttk.Style()
style.theme_use("clam")
style.configure(".", background=BG, foreground=TEXT, font=F(10))
style.configure("TFrame", background=BG)
style.configure("TLabel", background=BG, foreground=TEXT)
style.configure("Header.TLabel", font=F(16, True))
style.configure("Sub.TLabel", font=F(9), foreground=MUTED)
style.configure("Section.TLabel", font=F(9, True), foreground=MUTED, background=PANEL)
style.configure("Status.TLabel", font=F(10), background=PANEL)
style.configure("Warn.TLabel", font=F(9), foreground=AMBER, background=PANEL)
style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=TEXT, insertcolor=TEXT, bordercolor=BORDER, lightcolor=ENTRY_BG, darkcolor=ENTRY_BG, padding=6)
style.configure("TCombobox", fieldbackground=ENTRY_BG, background=PANEL2, foreground=TEXT, arrowcolor=ACCENT, bordercolor=BORDER, lightcolor=ENTRY_BG, darkcolor=ENTRY_BG, insertcolor=TEXT)
style.map("TCombobox", fieldbackground=[("readonly", ENTRY_BG)])
style.configure("TButton", background=PANEL2, foreground=TEXT, bordercolor=BORDER, focusthickness=0, padding=(14, 8), font=F(10))
style.map("TButton", background=[("active", "#31403a"), ("pressed", ACCENT_DARK)], foreground=[("disabled", MUTED)])
style.configure("Primary.TButton", background=ACCENT, foreground=ON_ACCENT, font=F(10, True))
style.map("Primary.TButton", background=[("active", ACCENT_HOV), ("pressed", ACCENT_PRS)])

try:
    ICONS = {
        "save": tk.PhotoImage(data=_build_icon("save", ON_ACCENT)),
        "folder": tk.PhotoImage(data=_build_icon("folder", ACCENT)),
        "restore": tk.PhotoImage(data=_build_icon("restore", ACCENT)),
        "copy": tk.PhotoImage(data=_build_icon("copy", ACCENT)),
        "play": tk.PhotoImage(data=_build_icon("play", ACCENT)),
        "stop": tk.PhotoImage(data=_build_icon("stop", DANGER)),
    }
except tk.TclError:
    ICONS = {}
    print("Hinweis: PNG-Icons werden von diesem Tk nicht unterstützt – GUI läuft ohne Icons.", file=sys.stderr)


def _card(parent):
    return tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)


def _section_label(card, text):
    lbl = ttk.Label(card, text=text, style="Section.TLabel", anchor="w")
    lbl.grid(row=0, column=0, columnspan=3, sticky="we", padx=14, pady=(10, 0))
    return lbl


# ---------------------------------------------------------
# Info-Dialog, der sich selbst schließt
# ---------------------------------------------------------
_INFO_TIMEOUT_MS = 10000        # reine Info-Meldungen schließen nach 10 Sekunden
_info_dialog = None


def show_info(title, message, timeout_ms=_INFO_TIMEOUT_MS):
    """Info-Dialog mit nur "OK", der sich nach timeout_ms selbst schließt.

    Ersetzt messagebox.showinfo() für reine Erfolgs-/Hinweismeldungen: kein
    Klick nötig, der Benutzer kann sofort weiterarbeiten (nicht modal).
    Entscheidungen (askyesno) und Fehler (showerror) bleiben bei messagebox,
    weil dort eine Reaktion erforderlich ist.
    """
    global _info_dialog

    # Offene Meldung schließen, damit sich Hinweise nicht stapeln
    if _info_dialog is not None:
        try:
            _info_dialog.destroy()
        except tk.TclError:
            pass
        _info_dialog = None

    win = tk.Toplevel(root)
    win.title(title)
    win.configure(bg=PANEL)
    win.transient(root)
    win.resizable(False, False)

    frame = tk.Frame(win, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
    frame.pack(fill="both", expand=True)

    tk.Label(frame, text=title, bg=PANEL, fg=TEXT, font=F(11, True),
             anchor="w").pack(fill="x", padx=18, pady=(14, 4))
    tk.Label(frame, text=message, bg=PANEL, fg=TEXT, font=F(10), justify="left",
             anchor="w", wraplength=430).pack(fill="x", padx=18)

    seconds = max(1, int(timeout_ms / 1000))

    def hint_text(rest):
        return f"Schließt automatisch in {rest} Sekunde{'n' if rest != 1 else ''} …"

    hint = tk.Label(frame, text=hint_text(seconds),
                    bg=PANEL, fg=MUTED, font=F(8), anchor="w")
    hint.pack(fill="x", padx=18, pady=(8, 0))

    def close(*_args):
        global _info_dialog
        if _info_dialog is win:
            _info_dialog = None
        try:
            win.destroy()
        except tk.TclError:
            pass

    def countdown(rest):
        if rest > 0:
            hint.config(text=hint_text(rest))
            win.after(1000, countdown, rest - 1)

    ttk.Button(frame, text="OK", style="Primary.TButton",
               command=close).pack(fill="x", padx=18, pady=(10, 14))

    win.protocol("WM_DELETE_WINDOW", close)
    win.bind("<Return>", close)
    win.bind("<Escape>", close)

    # mittig über dem Hauptfenster positionieren
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = root.winfo_rootx() + max(0, (root.winfo_width() - w) // 2)
    y = root.winfo_rooty() + max(0, (root.winfo_height() - h) // 3)
    win.geometry(f"+{x}+{y}")
    win.lift()

    _info_dialog = win
    win.after(timeout_ms, close)
    win.after(1000, countdown, seconds - 1)


# ---------------------------------------------------------
# Backup-Info: lokale ZIP-Vorschau und optionale CurseForge/CFWidget-
# Metadaten (ehemals backup_info.py, in ccm.py integriert).
# Die ZIP wird nie entpackt. Spieler, Karten und Mod-IDs kommen aus
# ausgewaehlten Eintraegen; online werden ausschliesslich numerische
# Mod-IDs abgefragt.
# ---------------------------------------------------------
CFWIDGET_URL = "https://api.cfwidget.com/ark-survival-ascended/mods/{id}"
CURSEFORGE_SEARCH = (
    "https://www.curseforge.com/ark-survival-ascended/search?class=mods&"
    "page=1&pageSize=20&sortBy=relevancy&search={id}"
)
CACHE_TTL = 24 * 60 * 60
ICON_CACHE_TTL = 7 * 24 * 60 * 60
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_ICON_BYTES = 3 * 1024 * 1024


@dataclass(frozen=True)
class MapInfo:
    internal: str
    name: str
    last_played: bool = False
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class BackupInfo:
    filename: str
    size: int
    entry_count: int
    config_source: str
    players: tuple[str, ...]
    maps: tuple[MapInfo, ...]
    mod_ids: tuple[int, ...]
    warnings: tuple[str, ...] = ()


@dataclass
class ModInfo:
    id: int
    title: str
    creator: str = ""
    description: str = ""
    created_at: str = ""
    updated_at: str = ""
    thumbnail: str = ""
    url: str = ""
    categories: tuple[str, ...] = ()
    version: str = ""
    error: str = ""
    warning: str = ""
    from_cache: bool = False
    offline: bool = False
    icon_data: bytes | None = field(default=None, repr=False)


# Interne ARK-Bezeichnungen auf die ueblichen Anzeigenamen abbilden.
MAP_NAMES = {
    "theisland": "The Island",
    "scorchedearth": "Scorched Earth",
    "aberration": "Aberration",
    "extinction": "Extinction",
    "thecenter": "The Center",
    "ragnarok": "Ragnarok",
    "valguero": "Valguero",
    "genesis": "Genesis",
    "genesis2": "Genesis: Part 2",
    "crystal isles": "Crystal Isles",
    "crystalisles": "Crystal Isles",
    "fjordur": "Fjordur",
    "lostcolony": "Lost Colony",
    "thevolcano": "The Volcano",
}


def map_key(internal: str) -> str:
    """Vergleichsschluessel ohne World-Partition-/Persistent-Suffix."""
    base = re.sub(r"_(?:WP|P)$", "", internal.strip(), flags=re.I)
    return base.casefold()


def map_display_name(internal: str) -> str:
    base = re.sub(r"_(?:WP|P)$", "", internal.strip(), flags=re.I)
    known = MAP_NAMES.get(base.casefold())
    if known:
        return known
    base = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", base)
    base = base.replace("_", " ").replace("-", " ").strip()
    return base[:1].upper() + base[1:] if base else internal


def _decode_ini(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def _config_score(name: str) -> tuple:
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    if parts[-1].casefold() != "gameusersettings.ini":
        return (999, 999, normalized)
    # Historischen Sicherungsordner und GameUserSettings~...-Dateien ausschliessen.
    if any("~" in part for part in parts):
        return (999, 999, normalized)
    priority = {
        "config/windows/gameusersettings.ini": 0,
        "config/linux/gameusersettings.ini": 1,
        "config/windowsnoeditor/gameusersettings.ini": 2,
        "config/gameusersettings.ini": 3,
    }.get(normalized.casefold(), 4)
    return (priority, len(parts), normalized)


def _select_config(infos: Iterable[ZipInfo]) -> ZipInfo | None:
    candidates = [i for i in infos if _config_score(i.filename)[0] < 999]
    return min(candidates, key=lambda i: _config_score(i.filename)) if candidates else None


def _save_stem(name: str) -> str | None:
    lower = name.casefold()
    for suffix in (".ark~new", ".ark_last", ".arkbak", ".ark"):
        if lower.endswith(suffix):
            return name[:-len(suffix)]
    return None


def _clean_map_stem(stem: str) -> str:
    previous = None
    while stem and stem != previous:
        previous = stem
        stem = re.sub(r"_\d{4}$", "", stem)
        stem = re.sub(
            r"_\d{2}\.\d{2}\.\d{4}_\d{2}\.\d{2}\.\d{2}$", "", stem)
    return stem


def _map_name_from_path(name: str) -> str | None:
    normalized = name.replace("\\", "/")
    parts = PurePosixPath(normalized).parts
    stem = _save_stem(parts[-1])
    if not stem:
        return None
    if len(parts) >= 3 and parts[0].casefold() == "savedarkslocal":
        return _clean_map_stem(stem) or parts[1]
    if len(parts) >= 2 and parts[0].casefold() == "savegames":
        return _clean_map_stem(stem)
    return None


def _read_fstring(data: bytes, offset: int) -> tuple[str | None, int]:
    """Eine begrenzte Unreal-FString lesen (UTF-8 oder UTF-16LE)."""
    if offset < 0 or offset + 4 > len(data):
        return None, offset
    length = struct.unpack_from("<i", data, offset)[0]
    if length == 0:
        return "", offset + 4
    if length > 0:
        if length > 257 or offset + 4 + length > len(data):
            return None, offset
        raw = data[offset + 4:offset + 4 + length]
        if not raw.endswith(b"\0"):
            return None, offset
        try:
            return raw[:-1].decode("utf-8"), offset + 4 + length
        except UnicodeDecodeError:
            return None, offset
    count = -length
    if count > 128 or offset + 4 + count * 2 > len(data):
        return None, offset
    raw = data[offset + 4:offset + 4 + count * 2]
    if not raw.endswith(b"\0\0"):
        return None, offset
    try:
        return raw[:-2].decode("utf-16le"), offset + 4 + count * 2
    except UnicodeDecodeError:
        return None, offset


def _plausible_player(value: str | None) -> bool:
    return bool(
        value and len(value) <= 64 and value not in {
            "None", "PlayerName", "StrProperty", "RedpointEOS"
        }
        and all(c.isprintable() for c in value)
        and not value.startswith("/")
        and not value.endswith("Property")
    )


def player_names_in_bytes(data: bytes) -> set[str]:
    """PlayerName-StrProperty-Werte aus serialisierten ARK-Daten lesen."""
    names: set[str] = set()
    for match in re.finditer(b"PlayerName\x00", data):
        key_offset = match.start() - 4
        if key_offset < 0 or key_offset + 4 > len(data):
            continue
        if struct.unpack_from("<i", data, key_offset)[0] != 11:
            continue
        property_type, position = _read_fstring(data, match.end())
        if property_type != "StrProperty":
            continue
        # Bei ARK stehen zwischen Property-Typ und Wert neun Metadaten-Bytes.
        # Die weiteren Offsets sind Toleranz fuer aeltere/abweichende Serialisierungen.
        for skip in (9, 0, 4, 8, 12, 16):
            value, _end = _read_fstring(data, position + skip)
            if _plausible_player(value):
                names.add(value)
                break
    return names


def player_names_in_stream(stream: BinaryIO) -> set[str]:
    """Wie player_names_in_bytes, aber mit begrenztem Speicherverbrauch."""
    names: set[str] = set()
    tail = b""
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        data = tail + chunk
        names.update(player_names_in_bytes(data))
        tail = data[-512:]
    return names


def _current_save_scores(info: ZipInfo, stem: str) -> tuple:
    parts = PurePosixPath(info.filename.replace("\\", "/")).parts
    folder = parts[-2].casefold() if len(parts) >= 2 else ""
    cleaned = _clean_map_stem(stem).casefold()
    expected = {folder, f"{folder}_wp"}
    if folder.endswith("_wp"):
        expected.add(folder[:-3])
    exact = cleaned in expected
    modified = cleaned != stem.casefold()
    # Kanonische Datei vor manuellen Sicherungen; danach ZIP-Datum abwaerts.
    rank = 0 if exact else 2 if modified else 1
    date = tuple(-v for v in info.date_time)
    return rank, date, len(info.filename), info.filename


def _player_scan_infos(infos: list[ZipInfo]) -> list[ZipInfo]:
    groups: dict[tuple, list[tuple[ZipInfo, str]]] = {}
    selected: list[ZipInfo] = []
    for info in infos:
        normalized = info.filename.replace("\\", "/")
        lower = normalized.casefold()
        if "~bkp" in lower:
            continue
        if lower.endswith((".arkprofile", ".arkprofile~new", ".arktribe")):
            selected.append(info)
            continue
        stem = _save_stem(normalized)
        if not stem or not lower.endswith((".ark", ".ark_last", ".ark~new")):
            continue
        parts = PurePosixPath(normalized).parts
        if not parts or parts[0].casefold() not in {"savedarkslocal", "savegames"}:
            continue
        parent = normalized.rsplit("/", 1)[0]
        identity = map_key(_clean_map_stem(stem))
        groups.setdefault((parent, identity), []).append((info, stem))
    for candidates in groups.values():
        selected.append(min(candidates,
                            key=lambda item: _current_save_scores(*item))[0])
    return selected


def read_backup_info(path: str | os.PathLike[str]) -> BackupInfo:
    """Spieler, Karten und ActiveMods aus einer ZIP lesen, ohne sie zu entpacken."""
    path = Path(path)
    warnings: list[str] = []
    players: dict[str, str] = {}
    maps: dict[str, dict] = {}
    mod_ids: list[int] = []
    config_source = ""

    def add_player(name: str) -> None:
        if _plausible_player(name):
            players.setdefault(name.casefold(), name)

    def add_map(internal: str, source: str, last: bool = False) -> None:
        if not internal:
            return
        key = map_key(internal)
        record = maps.setdefault(key, {
            "internal": internal, "sources": set(), "last": False,
        })
        record["sources"].add(source)
        record["last"] = record["last"] or last
        if last:
            record["internal"] = internal

    with ZipFile(path) as archive:
        infos = archive.infolist()
        config = _select_config(infos)
        if config is None:
            warnings.append("Keine aktuelle GameUserSettings.ini gefunden.")
        else:
            config_source = config.filename
            if config.file_size > MAX_JSON_BYTES:
                warnings.append("GameUserSettings.ini ist zu gross zum Lesen.")
            else:
                text = _decode_ini(archive.read(config))
                for line in text.splitlines():
                    if re.match(r"^\s*ActiveMods\s*=", line, re.I):
                        value = line.split("=", 1)[1]
                        for mod_id in re.findall(r"\d+", value):
                            number = int(mod_id)
                            if number not in mod_ids:
                                mod_ids.append(number)
                    elif re.match(r"^\s*PlayedMaps\s*=", line, re.I):
                        add_map(line.split("=", 1)[1].strip(), "PlayedMaps")
                    elif re.match(r"^\s*Last(?:Hosted)?MapPlayed\s*=", line, re.I):
                        add_map(line.split("=", 1)[1].strip(), "zuletzt", True)
                    elif re.match(r"^\s*agreedToTerms\s*=", line, re.I):
                        for name in re.findall(r'\("([^"]+)",\s*\d{4}\.', line):
                            add_player(name)

        for info in infos:
            internal = _map_name_from_path(info.filename)
            if internal:
                add_map(internal, "Spielstand")

        for info in _player_scan_infos(infos):
            try:
                with archive.open(info) as stream:
                    for name in player_names_in_stream(stream):
                        add_player(name)
            except (OSError, RuntimeError, BadZipFile, NotImplementedError) as exc:
                warnings.append(f"Spielerprofil nicht lesbar: {info.filename} ({exc})")

    if not players:
        warnings.append("Keine Spielernamen gefunden.")
    if not maps:
        warnings.append("Keine ARK-Karten gefunden.")
    if not mod_ids:
        warnings.append("Keine ActiveMods gefunden.")

    map_infos = tuple(sorted(
        (MapInfo(
            internal=record["internal"],
            name=map_display_name(record["internal"]),
            last_played=record["last"],
            sources=tuple(sorted(record["sources"])),
        ) for record in maps.values()),
        key=lambda item: (item.name.casefold(), item.internal.casefold()),
    ))
    return BackupInfo(
        filename=path.name,
        size=path.stat().st_size,
        entry_count=len(infos),
        config_source=config_source,
        players=tuple(sorted(players.values(), key=str.casefold)),
        maps=map_infos,
        mod_ids=tuple(mod_ids),
        warnings=tuple(warnings),
    )


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        elif not self.hidden and tag in {"p", "br", "li", "h1", "h2", "h3", "div"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden:
            self.hidden -= 1
        elif not self.hidden and tag in {"p", "li", "h1", "h2", "h3", "div"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_to_text(value: str, limit: int = 600) -> str:
    parser = _TextExtractor()
    parser.feed(value or "")
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def format_date(value: str) -> str:
    value = value or ""
    if not value:
        return "unbekannt"
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d.%m.%Y")
    except (ValueError, AttributeError):
        return value[:10]


def normalize_mod(mod_id: int, raw: dict) -> ModInfo:
    files = raw.get("files") or []
    updated = max((f.get("uploaded_at", "") for f in files), default="")
    download = raw.get("download") or {}
    updated = updated or download.get("uploaded_at", "") or raw.get("updated_at", "")
    members = raw.get("members") or raw.get("authors") or []
    creators = [m.get("username") or m.get("name") for m in members
                if isinstance(m, dict)]
    creators = [name for name in creators if name]
    urls = raw.get("urls") or {}
    description = raw.get("summary") or html_to_text(raw.get("description", ""))
    return ModInfo(
        id=mod_id,
        title=raw.get("title") or raw.get("name") or f"Mod {mod_id}",
        creator=", ".join(creators),
        description=html_to_text(description),
        created_at=raw.get("created_at", ""),
        updated_at=updated,
        thumbnail=raw.get("thumbnail") or (raw.get("logo") or {}).get("thumbnailUrl", ""),
        url=(urls.get("curseforge") or urls.get("project") or
             CURSEFORGE_SEARCH.format(id=mod_id)),
        categories=tuple(raw.get("categories") or ()),
        version=str(download.get("version") or ""),
    )


class RequestGate:
    """Einfacher gemeinsamer Mindestabstand fuer öffentliche API-Aufrufe."""

    def __init__(self, interval: float = 0.4):
        self.interval = interval
        self._next = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = max(0.0, self._next - now)
            self._next = max(now, self._next) + self.interval
        if delay:
            time.sleep(delay)


class _RetryLater(ValueError):
    pass


def _request(url: str, timeout: float, opener, gate: RequestGate | None,
             limit: int = MAX_JSON_BYTES) -> bytes:
    if gate:
        gate.wait()
    request = urllib.request.Request(
        url, headers={"User-Agent": "ARK-CCM/1.0 Backup-Info",
                      "Accept": "application/json, image/*;q=0.9, */*;q=0.1"})
    with opener(request, timeout=timeout) as response:
        status = (getattr(response, "status", None) or
                  (response.getcode() if hasattr(response, "getcode") else 200) or 200)
        data = response.read(limit + 1)
        if status == 202:
            raise _RetryLater("Projekt wird noch von CFWidget verarbeitet")
        return data


def _cache_file(cache_dir: str | os.PathLike[str] | None, mod_id: int,
                suffix: str) -> Path | None:
    return Path(cache_dir) / f"{mod_id}{suffix}" if cache_dir else None


def _read_mod_cache(path: Path | None) -> ModInfo | None:
    if not path or not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        fields = {key: value for key, value in raw.items()
                  if key in ModInfo.__dataclass_fields__}
        fields["categories"] = tuple(fields.get("categories", ()))
        fields["icon_data"] = None
        fields["from_cache"] = True
        fields["offline"] = False
        return ModInfo(**fields)
    except (OSError, ValueError, TypeError):
        return None


def _write_mod_cache(path: Path | None, info: ModInfo) -> None:
    if not path:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = asdict(info)
        raw.pop("icon_data", None)
        raw["from_cache"] = False
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        pass


def fetch_mod_info(mod_id: int, cache_dir=None, *, force: bool = False,
                   timeout: float = 15.0, opener=None,
                   gate: RequestGate | None = None) -> ModInfo:
    """Mod-Metadaten mit 24-h-Cache und Offline-Fallback laden."""
    opener = opener or urllib.request.urlopen
    cache = _cache_file(cache_dir, mod_id, ".json")
    cached = _read_mod_cache(cache)
    if cached and not force:
        try:
            if time.time() - cache.stat().st_mtime < CACHE_TTL:
                return cached
        except OSError:
            pass

    error = ""
    try:
        raw = None
        for attempt in range(2):
            try:
                data = _request(CFWIDGET_URL.format(id=mod_id), timeout, opener, gate)
            except _RetryLater:
                if attempt == 0:
                    time.sleep(2)
                    continue
                raise ValueError("Mod ist bei CFWidget noch in Verarbeitung (HTTP 202)")
            if len(data) > MAX_JSON_BYTES:
                raise ValueError("Antwort zu gross")
            raw = json.loads(data)
            break
        info = normalize_mod(mod_id, raw)
        _write_mod_cache(cache, info)
        return info
    except (OSError, ValueError, TypeError, urllib.error.URLError) as exc:
        error = str(exc)

    if cached:
        cached.offline = True
        cached.warning = f"Offline; Cache verwendet. {error}".strip()
        return cached
    return ModInfo(
        id=mod_id, title=f"Mod {mod_id}", error=error or "Unbekannter Fehler",
        url=CURSEFORGE_SEARCH.format(id=mod_id),
    )


def fetch_mod_icon(info: ModInfo, cache_dir=None, *, timeout: float = 15.0,
                   opener=None) -> bytes | None:
    """PNG/GIF-Icon laden und sieben Tage cachen; andere Formate auslassen."""
    if (not info.thumbnail or
            urllib.parse.urlparse(info.thumbnail).scheme not in {"http", "https"}):
        return None
    opener = opener or urllib.request.urlopen
    cache = _cache_file(cache_dir, info.id, ".icon")
    cached_icon = None
    if cache and cache.is_file():
        try:
            cached_icon = cache.read_bytes()
            if (info.offline or
                    time.time() - cache.stat().st_mtime < ICON_CACHE_TTL):
                return cached_icon
        except OSError:
            cached_icon = None
    try:
        data = _request(info.thumbnail, timeout, opener, None, MAX_ICON_BYTES)
        if len(data) > MAX_ICON_BYTES:
            return None
        if not (data.startswith(b"\x89PNG\r\n\x1a\n") or
                data.startswith((b"GIF87a", b"GIF89a"))):
            return None
        if cache:
            try:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(data)
            except OSError:
                pass
        return data
    except (OSError, ValueError, urllib.error.URLError):
        return cached_icon

# ---------------------------------------------------------
# Backup-Info-Dialog (ehemals backup_info_ui.py, in ccm.py integriert).
# Nicht modales Tk-Popup; Worker-Threads greifen niemals auf Tk zu.
# Farben/FONT identisch zum Theme oben.
# ---------------------------------------------------------
LINK = "#8fc7ff"
FONT = "Segoe UI" if os.name == "nt" else "DejaVu Sans"

class BackupInfoDialog:
    """Nicht modales Popup; Worker threads greifen niemals auf Tk zu."""

    def __init__(self, parent, path, cache_dir=None):
        self.parent = parent
        self.path = Path(path)
        self.cache_dir = cache_dir
        self.events = queue.Queue()
        self.rows = {}
        self.images = {}
        self.completed = 0
        self.total = 0
        self.closed = False

        self.win = tk.Toplevel(parent)
        self.win.title(f"Backup-Info – {self.path.name}")
        self.win.geometry("960x720")
        self.win.minsize(720, 520)
        self.win.configure(bg=BG)
        self.win.transient(parent)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        header = tk.Frame(self.win, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(header, text=self.path.name, bg=BG, fg=TEXT,
                 font=(FONT, 12, "bold"), anchor="w", wraplength=900).pack(fill="x")
        self.status = tk.Label(header, text="ZIP wird gelesen …", bg=BG, fg=MUTED,
                               anchor="w")
        self.status.pack(fill="x", pady=(4, 0))

        style = ttk.Style(self.win)
        style.configure("BackupInfo.TNotebook", background=BG, borderwidth=0,
                        bordercolor=BORDER, lightcolor=BG, darkcolor=BG)
        style.configure("BackupInfo.TNotebook.Tab", background=PANEL2,
                        foreground=TEXT, bordercolor=BORDER,
                        lightcolor=BORDER, darkcolor=BORDER,
                        font=(FONT, 10, "bold"), padding=(18, 8))
        style.map("BackupInfo.TNotebook.Tab",
                  background=[("selected", ACCENT), ("active", ACCENT_HOV)],
                  foreground=[("selected", ON_ACCENT), ("active", ON_ACCENT)],
                  bordercolor=[("selected", ACCENT), ("active", ACCENT_HOV)])
        self.notebook = ttk.Notebook(self.win, style="BackupInfo.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=16, pady=8)
        self.overview = tk.Frame(self.notebook, bg=BG)
        self.mods = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.overview, text="Übersicht")
        self.notebook.add(self.mods, text="Mods")

        self.text = tk.Text(self.overview, bg=PANEL, fg=TEXT, wrap="word",
                            relief="flat", padx=16, pady=16,
                            insertbackground=TEXT, font=(FONT, 10))
        scroll = ttk.Scrollbar(self.overview, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.text.tag_configure("heading", foreground=ACCENT,
                                font=(FONT, 11, "bold"), spacing1=12, spacing3=4)
        self.text.tag_configure("muted", foreground=MUTED)
        self.text.tag_configure("warning", foreground=AMBER)
        self.text.tag_configure("last", foreground=ACCENT, font=(FONT, 10, "bold"))

        self.mod_status = tk.Label(self.mods, text="Noch keine Mod-Liste geladen.",
                                   bg=BG, fg=MUTED, anchor="w")
        self.mod_status.pack(fill="x", padx=4, pady=(4, 6))
        self.canvas = tk.Canvas(self.mods, bg=BG, highlightthickness=0)
        bar = ttk.Scrollbar(self.mods, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.mod_frame = tk.Frame(self.canvas, bg=BG)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.mod_frame, anchor="nw")
        self.mod_frame.bind("<Configure>", self._update_scrollregion)
        self.canvas.bind("<Configure>", self._update_canvas_width)
        self.win.bind("<MouseWheel>", self._mousewheel)
        self.win.bind("<Button-4>", self._mousewheel)
        self.win.bind("<Button-5>", self._mousewheel)

        footer = tk.Frame(self.win, bg=BG)
        footer.pack(fill="x", padx=16, pady=(4, 12))
        tk.Label(footer, bg=BG, fg=MUTED, anchor="w",
                 text="Nur Mod-IDs werden online abgefragt; ZIP-Inhalte bleiben lokal. "
                      "Metadaten:").pack(side="left")
        link = tk.Label(footer, text="CFWidget / CurseForge", bg=BG, fg=LINK,
                        cursor="hand2")
        link.pack(side="left", padx=(4, 0))
        link.bind("<Button-1>", lambda _event: self._open_url("https://cfwidget.com/"))

        self.win.after(100, self._poll)
        threading.Thread(target=self._load, daemon=True).start()

    def _update_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _update_canvas_width(self, event):
        self.canvas.itemconfigure(self.canvas_window, width=event.width)
        wrap = max(200, event.width - 150)
        for row in self.rows.values():
            for key in ("meta", "description", "dates"):
                row[key].config(wraplength=wrap)

    def _mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            direction = -1
        elif getattr(event, "num", None) == 5:
            direction = 1
        else:
            direction = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(direction, "units")
        return "break"

    @staticmethod
    def _open_url(url):
        if urllib.parse.urlparse(url).scheme in {"http", "https"}:
            webbrowser.open_new_tab(url)

    def _load(self):
        try:
            info = read_backup_info(self.path)
        except Exception as exc:
            self.events.put(("error", str(exc)))
            return
        self.events.put(("local", info))
        gate = RequestGate(0.4)

        def load_mod(mod_id):
            mod = fetch_mod_info(mod_id, self.cache_dir, gate=gate)
            mod.icon_data = fetch_mod_icon(mod, self.cache_dir)
            return mod

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(load_mod, mod_id): mod_id
                       for mod_id in info.mod_ids}
            for future in as_completed(futures):
                mod_id = futures[future]
                try:
                    mod = future.result()
                except Exception as exc:
                    mod = ModInfo(
                        id=mod_id, title=f"Mod {mod_id}", error=str(exc),
                        url=CURSEFORGE_SEARCH.format(id=mod_id))
                self.events.put(("mod", mod))
        self.events.put(("done", None))

    def _poll(self):
        if self.closed:
            return
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "local":
                    self._show_local(payload)
                elif kind == "mod":
                    self._show_mod(payload)
                    self.completed += 1
                    self.mod_status.config(
                        text=f"{self.completed}/{self.total} Mods geladen")
                elif kind == "done":
                    self.mod_status.config(
                        text=(f"{self.completed}/{self.total} Mods geladen – fertig"
                              if self.total else "Keine ActiveMods gefunden."))
                elif kind == "error":
                    self.status.config(text=f"Fehler: {payload}", fg=DANGER)
                    self._show_error(payload)
        except queue.Empty:
            pass
        if not self.closed:
            self.win.after(100, self._poll)

    def _show_error(self, message):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", "Die Backup-Vorschau konnte nicht gelesen werden.\n\n",
                         "heading")
        self.text.insert("end", message, "warning")
        self.text.configure(state="disabled")
        self.mod_status.config(text="Keine Daten verfügbar.", fg=DANGER)

    def _show_local(self, info: BackupInfo):
        self.total = len(info.mod_ids)
        self.status.config(text=f"{info.entry_count} ZIP-Einträge · "
                                f"{info.size / 1024 / 1024:.1f} MiB · "
                                f"{self.total} ActiveMods")
        self.notebook.tab(self.mods, text=f"Mods ({self.total})")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", "ZIP-DATEI\n", "heading")
        self.text.insert("end", f"{info.filename}\n{info.size} Bytes · "
                                f"{info.entry_count} Einträge\n")
        self.text.insert("end", f"Config: {info.config_source or 'nicht gefunden'}\n",
                         "muted")

        self.text.insert("end", "\nSPIELER\n", "heading")
        self.text.insert("end", ", ".join(info.players) or "Keine Namen gefunden.")
        self.text.insert("end", "\n\nKARTEN\n", "heading")
        if info.maps:
            for card in info.maps:
                self.text.insert("end", f"• {card.name}  [{card.internal}]")
                if card.last_played:
                    self.text.insert("end", "  – zuletzt gespielt", "last")
                self.text.insert("end", "\n")
        else:
            self.text.insert("end", "Keine Karten gefunden.")
        if info.warnings:
            self.text.insert("end", "\nHINWEISE\n", "heading")
            for warning in info.warnings:
                self.text.insert("end", f"• {warning}\n", "warning")
        self.text.configure(state="disabled")
        self._build_mod_rows(info.mod_ids)

    def _build_mod_rows(self, mod_ids):
        for child in self.mod_frame.winfo_children():
            child.destroy()
        self.rows.clear()
        for mod_id in mod_ids:
            row = tk.Frame(self.mod_frame, bg=PANEL, padx=12, pady=10)
            row.pack(fill="x", pady=3)
            icon = tk.Label(row, text="…", width=7, bg=PANEL, fg=MUTED)
            icon.grid(row=0, column=0, rowspan=4, sticky="n", padx=(0, 12))
            title = tk.Label(row, text=f"Mod {mod_id}", bg=PANEL, fg=TEXT,
                             font=(FONT, 11, "bold"), anchor="w", cursor="hand2")
            title.grid(row=0, column=1, sticky="we")
            meta = tk.Label(row, text="Metadaten werden geladen …", bg=PANEL,
                            fg=MUTED, anchor="w", wraplength=800, justify="left")
            meta.grid(row=1, column=1, sticky="we", pady=(3, 0))
            description = tk.Label(row, text="", bg=PANEL, fg=TEXT, anchor="w",
                                   wraplength=800, justify="left")
            description.grid(row=2, column=1, sticky="we", pady=(5, 0))
            dates = tk.Label(row, text=f"ID: {mod_id}", bg=PANEL, fg=MUTED,
                             anchor="w", wraplength=800, justify="left")
            dates.grid(row=3, column=1, sticky="we", pady=(5, 0))
            row.columnconfigure(1, weight=1)
            self.rows[mod_id] = {
                "icon": icon, "title": title, "meta": meta,
                "description": description, "dates": dates,
            }
        self.mod_status.config(text=f"0/{len(mod_ids)} Mods geladen")
        self._update_scrollregion()

    def _show_mod(self, info: ModInfo):
        row = self.rows.get(info.id)
        if not row:
            return
        url = info.url or CURSEFORGE_SEARCH.format(id=info.id)
        row["title"].config(text=info.title, fg=DANGER if info.error else TEXT)
        row["title"].bind("<Button-1>",
                          lambda _event, target=url: self._open_url(target))
        if info.error:
            row["meta"].config(text=info.error, fg=DANGER)
        else:
            details = []
            if info.creator:
                details.append(f"von {info.creator}")
            if info.categories:
                details.append(", ".join(info.categories))
            if info.warning:
                details.append(info.warning)
            row["meta"].config(text="  ·  ".join(details) or "Keine Details verfügbar",
                               fg=AMBER if info.warning else MUTED)
        row["description"].config(
            text=info.description or "Keine Beschreibung verfügbar.")
        version = f"  ·  Version {info.version}" if info.version else ""
        row["dates"].config(
            text=(f"Erstellt: {format_date(info.created_at)}  ·  "
                  f"Letztes Update: {format_date(info.updated_at)}"
                  f"{version}  ·  ID: {info.id}"))
        if info.icon_data:
            try:
                original = tk.PhotoImage(data=info.icon_data)
                factor = max(1, math.ceil(max(original.width(), original.height()) / 64))
                image = (original.subsample(factor, factor) if factor > 1 else original)
                # Bei Bildern interpretiert Tk width als Pixel, bei Text als Zeichen.
                row["icon"].config(image=image, text="", width=64)
                self.images[info.id] = (original, image)
            except tk.TclError:
                row["icon"].config(text="—", image="", width=7)
        else:
            row["icon"].config(text="—", image="", width=7)
        self._update_scrollregion()

    def close(self):
        self.closed = True
        self.win.destroy()


_current_dialog = None


def show_backup_info(parent, selected: str, saves_dir, cache_dir=None):
    """Auswahl validieren und genau ein Vorschau-Popup oeffnen."""
    global _current_dialog
    if not selected:
        messagebox.showerror("Backup-Info", "Bitte zuerst eine Sicherung auswählen.")
        return None
    filename = selected if selected.casefold().endswith(".zip") else f"{selected}.zip"
    if Path(filename).name != filename:
        messagebox.showerror("Backup-Info", "Ungültiger Sicherungsname.")
        return None
    base = Path(saves_dir).resolve()
    path = (base / filename).resolve()
    if path.parent != base or not path.is_file():
        messagebox.showerror("Backup-Info", f"Sicherung nicht gefunden:\n{path}")
        return None
    if _current_dialog is not None and not _current_dialog.closed:
        if _current_dialog.path == path:
            _current_dialog.win.lift()
            _current_dialog.win.focus_set()
            return _current_dialog
        _current_dialog.close()
    _current_dialog = BackupInfoDialog(parent, path, cache_dir)
    return _current_dialog


# ---------------------------------------------------------
# Animierter Dinosaurier (läuft langsam im Header hin und her)
# ---------------------------------------------------------
# ---------------------------------------------------------
# Sprite-Daten: 3 Bit je Pixel, Index 0 = transparent, 1..7 = RGB-Palette.
# Zeilen werden MSB-first gepackt und auf Byte-Grenzen aufgefuellt;
# danach zlib + Base85. Die Palette ist ein Hexstring aus je 6 Zeichen
# pro Farbe (RRGGBB), beginnend mit Index 1. Gemeinsame Vorlagen:
#   python3 tools/sprites.py export          # PNGs zum Bearbeiten
#   python3 tools/sprites.py import <png> --apply
# RGB-Vorlagen werden beim Import direkt auf hoechstens sieben Shape-
# Farben reduziert; ein ASCII-Zwischenformat ist nicht mehr noetig.
# ---------------------------------------------------------
_PACKED = {
    "BRONTO_SPRITE_1": (48, 48, "92529c00000062356938183d894c920d050e9d5da7",
            "c-muN7+~P3GRXl&K&W@y?G9uC#wB~^|Ia`c;k8%)omqh_qWMz&tEVZ7$Vt_uXd*Awwxf#Z{C"
            "xfiRfKhR?j}?b1|iR++^wi?<|>Nmzz{irDiSm)2i0E;{*$WFMJA)GIX_zkRfH+!rV#@{k?Uw"
            "8EK4SRLKQJonf#17cN>x;O;skvM0vlNnSdfPDJW;+79?GhvOyv@8jwu(&AsHEcT)gi`y@}5*"
            "_kTW)lfvHOR7w|a{yh$A0CfqE`fBFO!Cx4gby$+cy5{GX}SO^BDl%(|NrwU^Z(oIfu)5c-`s"
            "7tmt4D@^Bv}-q#B^MC0iy%-TMF+xs<@PWUHEUP!v=o87ktCecA&elK=bc1E&95<s3NW^B^K="
            "cY+d_a*wJxFl^3O0E+-!qre0-9O!;e6*7}I04!5`%>"),
    "BRONTO_SPRITE_2": (48, 48, "91529b0000003e18436235699c5ca6894c920f0810",
            "c-muNpeJDRRGEY-!v6o;od?JQd^?xj&V7L_qP|e&k|(kVqpzpg8Bbkgku1+^YdqH?i#U0%)j"
            "<`>@-%Wn6{++zyM!Xbz^-;%$a5o#3nzI`-qwTaXrIZ_4yYo2kEPIjS}=JLn#h#NUT7jEbCu9"
            "SW6F$Ms3IaN+b*DqEWs3cfhHoSatBp}@ubS^9nAm#BZ8Xoqsrv@v3rYa6_7<{=RPXVb3xKIc"
            "?(b^Kdk{K@=Rq?-lU|G$!<RowomfhHg}`Sv-`**Dl;Cc+<E*KMdYc<B+s2&AR@v?fFg6Zv`q"
            "3;dwBpF8bFarejxGN7H|<@1gYH4-SRjYqV4}F&q==9)GSr{f3AV}h11Hnd+DF8>n3@!>UKcf"
            "=;b?ii^$e*w_h+mJqr`*+`?@7?Y0Ml%tZyLNbMGutsoJhDM!E}-kv}aVB+&&U?>8I0As~3PZ"
            "jo;D*J&Vo+_XaU<8p&U<3pW#H4rt^SG0n"),
    "TREX_SPRITE_1": (48, 36, "e626101e060560110ab82118a11c13d82412e6321c",
            "c-muNpdL_ZK;<_u{*^)zU>EXR=8Ynv<aumWNdl^f%A^z>WD#YP3zIxABAc!CdcCmOjx9(cs&"
            "h)`yg43q0U^T5sWR=P+NCTcMQgWR`)HM{n}HCS<f$NMESzbofNUT0k(r#+!chEDF5$Uh#sy>"
            "%Zy}$S<H<+@OlgmN)FOEu5F)asMxJJeQhN|0b92=^jf9sOB1D8d8BU&=yzr6%!W;(%xspkKJ"
            "FcKOX~|^GV;%>Pty7sCygWGoMP$wdzsZY`wN)Iuz-Z-z<Rk`{SF;&d7Iq?u@Jx<PU=T4<L5K"
            "v*yPCnk<cSCqp_U`79Z;fej+)vn)VQ7mj5bQr4gk|hOg8"),
    "TREX_SPRITE_2": (48, 36, "e5260f0200016e130ec0281c9e1b0ff32811300906",
            "c-muNAQz}Kpb0SEx`e{#KOlD^3q{1Z{+s${2V^ZVg;u|ptUwX*RC$zm7Fi^iQ(buDq$NlqX1"
            "CYOO=&lqfDqD-Eq(Ds?Pe50gstp$zM<;j)gEvWmbcsPeKZn|S*rjSn&hdl&S28Rt6z})B64F"
            "U=Q{5TNFwZ0W_T9NtU&gPzmQMMvByXPOjSufYL+|?5F%6026-ADUOWdO@^GbEp^;F^MTAf8z"
            "h!uKWwP4D1#lsI4+h&clY80?5GDh0y0DMR6_l|2G561<*$0qCo;+($mqiibk89u)Msc>h-v!"
            "3leq<4*S2q~S3z3}7AoJ`71H(Gq0)$9-956IQjZ6@lDz<|x@<fCr)BAN8=|P2r)C2%bnq7$"),
    "PTERA_SPRITE_1": (48, 36, "02080c0a304627a2dc30afea258cbc114b6e1475b6",
            "c-muN7_@*>Ws(CjpM`ntw%dWoA{KA&|Np)TNr3Uv&j0_vqKMqw_4}`C2eK}&|95ZdAe+pT`~"
            "REwCpb6Ar9t@ry{;b<U;@I@9S!sUOxmXc<$J1{^B$QhoiWK1D!@E<>#^Rl>(Y7K<5VEJq*W%"
            "FXBT<gF7i~~b_r}3%Or14m6^KAx!djlSx}8ClU$g#Omchbsj7?QAimp?S|=JduV_H{Lgj7NT"
            "?Vf51Y}pwj$XhJ_6XT$qRW#QSQ?N;7*!@Q3<&@L<tj)C"),
    "PTERA_SPRITE_2": (48, 36, "02070a227ca6279bd2144c6b09314c30b2ed1574ad",
            "c-muN80x?QmCL9yYo!7bUqNV+=XO;j5tc0b|NnnyASq#;Tz~uDO_(`Mo+=DlfB!$3b_*sy<+"
            "cm6{J+z=TVM(db%j)>&Mujp3RNJf(ruCKyXW5d+|8aE9w3pk+ivcZJG*?_ZL`mwDqEHSMV3t"
            "R&fVrRQ#dns>Xr#Ary3X-ggjL}brl#mRc_6ie}Q4`C9qMGASNcYIXQ@$pn8o7E;|eX0P_Agl"
            "K"),
    "TRICERATOPS_SPRITE_1": (54, 38, "8fc41f0000005b8b18374b1184b81f9dd22d0d1204",
            "c-muN80o+hix~S{EP}%8zcgS9n(n|5RK2UVqsdcc0*avCN3|U-lROnr1j|>N?)-T>cl{rPkd"
            "UL1r|I&QDwBLKBGfLAy~%01yi;Y{P1AiaF;4A%m(Hy#JI%J;U7ijT)LePvJm=c)ou=DvFPZZ"
            "LCfKPm$#Y|nXYRJ!C6i~tRRXP88|1m|+U;fAeIGysInLdfR5J0Br^>9mYTG>vph{=wOpgC7<"
            "f$?_a@!`)^HA>!#Z0<XHOUiba>*pmoeQ8!ng3s2@^;(p+>J}-Zd1DgcfaV7lR$-vDlb)*Oh*"
            "Kr%Ku-UDm&Ho|0<dD03rA@o`JzqZK+hiZJ1LTL~d6C1+8x_yCwg7D@>{QBz+|?X~n>);sFai"
            "po5?!%Onqq(*^)6z;$B"),
    "TRICERATOPS_SPRITE_2": (54, 38, "8ec31e0000005f901b86b91e0c100439510e9acd2e",
            "c-muN7&(B+6N{kURV;#=D?=~^H}>wr5M!KaxQoeCWde$rR;8L1>$ck&D1ynHx?5JNO!D<W5@"
            "fdX)X%x8GReDA0Vc#UA>@;1zw%F&lZu~i!31?Doqv8(Kf+UG+Z~l}4NwEqzSirW$=C2S+;+Q"
            "V#tW#RljmEYV323;w%Y}hzd{9#JPmjFloxsCZo8c`soDV|Xy>W^DH$j@$?bN*u_p&0f)<`Cl"
            "j5q2JXL1gZaMbwC)D=;Pi92<Px4fmEU9vw({KSq>9*tlUL64mD)vcos$765ofMrrtz}aE|Nk"
            "fZggn)1pibpfnfBqNbndo?Dw9%FrZ>QR#j0`zsDFOTq|zPpUclq1<<1KR)<l(=xu=Cv;es`H"
            "H5gdqpUhZSYM0^w6TARa$+G#$w9Oe&|7XAi!&YZ7u&mv7YtjnFd8IJ@;0OZR#pD4b6-Y=i0E"
            "xAOoB"),
    "BERG1_SPRITE": (48, 33, "00d26a0084631c1c1c",
            "c-qa-p$@_@5C&jK6BHO6mRu8-p!N(1uA2c22?jBN;T^EppM_+0A!ssz#_kOuybO0^gD?b^rJ"
            "4Bp_j<iX<3GOEwJv^8gC=<SOWNS!r$on^82Xk&ZZ}oU^IZiAol5B-SZ@qv3GGW+VMixpeXhi"
            "eCBHXb_a!}wbBb>s0>Y(~15?Zl7ggeAEX{<Nz6C60L%8=Tum?BNHGfG_L}Jeo<wLj-Oe)1dT"
            "5L5xDU$lwX6CHk;<TF2_AG;v-5JS0X4{vumk1zv7q*m6DCGeb5*}%0Yx_=`w_Ux0in0S}=aq"
            "b{2Yke2kN"),
    "BERG2_SPRITE": (48, 33, "00d26a0084631c1c1c",
            "c-muN7<s_#HkttA63+w#?{;njL#~>q4nqATm2I~@jSwQdOD3usd3#Lq^lX5NWGZ=TPV&r{6q"
            "E`TVfGaA^qdr^GbvbQ15^a4US-lG6(9){aRG@0r2xrk5D_VrDU*CAd1WArEV&7^+6N&bsjB7"
            ")L_q5_g>HaFE@~Qif{dNy=`qP0B*4}Q6A1!p1bU5eODB-4sseHV&^n+;ctLDWO*0@l86>ss0"
            "MH9ShUcW2DwAe{RYrqN@bUn90jLsY1w;^ujgA2HxK*w"),
    "BERG3_SPRITE": (48, 33, "00d26a0084631c1c1c",
            "c-muN7<s_#HkttA63+w#?{;njL#~>q4nqATm2I~@jSwQdOD3usd3#Lq^lX5NWGZ=TPV&r{6q"
            "E`TVfGaA^qdr^GbvbQ15^a4US-lG6(9){aRG@0r2xrk5D_VrDU*CAd1WArEV&7^+6N&bsjB7"
            ")L_q5_g>HaFE@~Qif{dNy=`qP0B*4}Q6A1!p1bU5eODB-4sseHV&^n+;ctLDWO*0@l86>ss0"
            "MH9ShUcW2DwAe{RYrqN@bUn90jLsY1w;^ujgA2HxK*w"),
    "BERG4_SPRITE": (79, 33, "00d26a0084631c1c1c",
            "c-qa<y^fne5CCAOxh~BKrMV6bRw$5CSUdqpJDlC{1SxXTA>F=1T1dq#Iyulqt2{u2wsx5)m8"
            "tH`%iIh<uJQmuvbF5DJIu`PX7k@ZqyEbOcTfMa_pZfw)NVj`T4%=V#sUo58sUP_X*Yh}+!a7"
            "mG=9zqCKPQ`Ahfi<8I(2nX~G){S)HtTm=t?r4X^68q5U4l!@L)Fl!6Hsy?kuy&~gNhJRndg+"
            "OBFIS50hJNCK4DHeDmDraZ(HY+n-&>uTKP$_-adY<U2V)+tM=72WgTr{KH3+uLuN^8uq8UQ-"
            "_WTyf;>)E3U9zZ{@KPZVv*Idkne>z1RD=&eC-)=Cskvj&!5GxQBgy_GD0R@vjCP^C6w(wwu+"
            "7j-Y9KJU#~Rl_IMX~;1?haAM4_WE@MtX%0u^`&$Y#>g4n7}i2GPu*quR*CMfwnM~c>P>okj("
            "q-BCMPH<Rk&rP!XxcO3qMyq=iEwetUGBt>jRub<5Bfo6rbRt7}KL=J&L+f@2U`n0J4Mhxt^>"
            "0Vvog#TK~G&&ot?Mv8d5*Rl>;4n#uLsb-M4sjU1UT;Zs8a2X}Hg^)%4#6=>A`OXNoQLCG??("
            "(@nmIpA;ZSqPOPIe}@53>0yJ1f&A~argW>^lP3^8cu-Za&p6c^#*mEFnI"),
    "TANNE_GROSS": (15, 28, "00d26a0084631c1c1c",
            "c-muNkV;?xf|EWV@*<eLl>;Q$JT)8OWG9$B=?f%{JXH-~qzRZb^VHnHz&OcMWf_cI1R^17AR"
            ";_Ka>@Z-ArOfyk^&?r&By?g$ReI96FpTX<Zio_yX^)8*o6Q94=l6"),
    "TANNE_KLEIN": (11, 18, "00d26a0084631c1c1c",
            "c-muNo58@qU=$1_OhAO$Yz79#NnQ!)1kWT-A9NyRlBZ?^g2+?}@@(MUHamxb0c0ouVQ&@$"),
    "BAUM_GROSS": (19, 26, "00d26a0084631c1c1c",
            "c-muNkj~u300e9&Ri@kk(ng*tlY$u-7$*T~uLK4j5bfy$r&GYRW&^2o29$=G!z%=#85cq9VK"
            "C`bnKT*Xj!Uj8Aa}sr#lVo+KmrW_?0_@+"),
    "STRAUCH_GROSS": (19, 12, "00d26a0084631c1c1c",
            "c-muNkW`s8gMop8?WD@2U<L-pO`a-~yb>6ACIM+rA1JNakOHPv8F0}VP?}fB(`5=!J>!x|nQ"
            "D`K7y#)y8zu"),
    "STRAUCH_KLEIN": (13, 9, "00d26a0084631c1c1c",
            "c-mty^VDo$oaCu$z%$8HWmyW4n4$tATtEbvn*kztfr4rPK_m{e"),
    "GRAS": (13, 9, "00d26a0084631c1c1c",
            "c-muN3(jF++~ld*z%$8H)qrslj0GlACV8qX0~4MqlRQ-b6Rr&+"),
    "TANNE_GROSS_2X": (30, 56, "00d26a0084631c1c1c",
            "c-muN0D@Bq3~+$NX7ltR$Tpee*#H;6odXv)^3;ThGfwhUH6Ve_tKzAt1{2@r>AL~S=9%QFvJ"
            "4A51<0Oq056-_Q^-?g$qa~iF3>JBsJIGH&7>I^Y)LRX7%yAO1;m~VW=n(Zx(#NZ1gr5%z{6("
            "q1hc`xh{B!-Q3Gb*gxHk>4orv|P>>SAW}F0N1A~-tNhgHu2@GB{s2g(8)F82WU~FLU;$rhE!"
            "PKiU@NR<HyA2%R5H#fgE;g9z1d|Q9+ivG>I|U{Wpr<{COAs~y!@H1j"),
    "TANNE_KLEIN_2X": (22, 36, "00d26a0084631c1c1c",
            "c-muNVBlHC00D4D%9I0Wj7$|MBX=8w!K^ZA1}Z~RWl}IIL&{~+WH3WIWy)<Z<D|+YuLP_NHc"
            "ypFo<1PPM4$+maT91x4v=94lG1Fz$6#CnW*9Iqn1L9+K#@rxhN=OA!2@QfEJHAOmB3PJ47{7"
            "b+P5*JK%}M|z+?a^k10S_L+-ZQIm>QC!hu%}<Ocu;P)w="),
    "BAUM_GROSS_2X": (38, 52, "00d26a0084631c1c1c",
            "c-muN0D{}O+dzl`0?a&BCIOLG4w%O~3BvW%YyfdnU|dxLAdguE##LDc<VqsAQw}gNoJ8TWc_"
            "O%z8W@c5aTzD!<MNQgO(C8;<-kC3Gf=rGURcI}#^n`4;UWhPFj5#7p>UA{78HXfs9d&AIM)X"
            "hy%%9zuLKZR3dRivrv+vgD0c=VrDQ@}vg81S%ew?@tQi9=A%T?oHo&;xWR}2y06fbW7zP2CR"
            "}IPl05&JaY5"),
    "STRAUCH_GROSS_2X": (38, 24, "00d26a0084631c1c1c",
            "c-muNU|?YLRGH+dvWx)=jKJI}2OvDgNnq}z8DJiB4wM@V=H666=0eN?A+H>`IbfvO05=DOR1"
            "HwLK&yF>xl<0Ha3?jSP>-8|%0;t?R|tj6xCq5n3??XUW?<`tuwB4DVqm!B0^&}}R0;BI0CJ@"
            ">LDIK*x6RIBU;qGP3v0g"),
    "STRAUCH_KLEIN_2X": (26, 18, "00d26a0084631c1c1c",
            "c-muNU{0Cjsj`d#2qaa2tSJY8tdk(tq!|nhW}Z+M<0J?xn1Kh%@=8d7vOIm@EDaUBEEhN{1q"
            "&+!&f*n<nasGvQ&nY>$E2VH2D3??+ivHo%w_-p{u4M;"),
    "GRAS_2X": (26, 18, "00d26a0084631c1c1c",
            "c-muNVBp<$JAnZVQYLx%z*wH14Il=y$|O%s0}x9R$Wm2<v%q2}H70q1#n?Q7ER`h(Agn-@Ni"
            "!H2j679^fUL<tRv?%)gMo2UCy2FZGL)q%6wJT_VgXT50?!nnj!vLK2`Mm^4}#?hv=xjz02>)"
            "9?E"),
    "STEGO_SPRITE_1": (54, 38, "090400f197005a3002ba4b08eb8c03faa000cc6b06",
            "c-muN7zH>$0~Rq>OhF+AJpl~C9gam#3<_v^j{yZ4ThIl)CwZJk7d&xylcx--ASdfj)oY$PPZ"
            "%7K1Y^`+t9qThbcUG&AvP&?s%om&sY!Qd!UY-i|G%B7{nYDx&?kSmAai}~)^D$EJuAP?zj^{"
            "DD0M(;QqXHH&&;n=RcEk3#F##vnKj8%HPut|Q}B}A29OXCn-qR`+ewvGUZ<u`)z<w05ftBcJ"
            "MDI6?j+BUNxyT$Vj37hg6#kQfAY+(zjm`~(*6I}PBuA%gT+&267xx;-0kxxEtyoiecKsWSaF"
            "}+;i)ozs_G`rN<FwBr{oR?2Ek2wMhrZ6bA6yuz^OA082Gn!CowRX-OhmuGOA1f3IYuWlN2Wb"
            "06#}*oB"),
    "STEGO_SPRITE_2": (54, 38, "070300f29700492701d5650af9a000a14505e78a02",
            "c-muN7zGRr4HzN<46G9{1cey#jW7hCIo@`2P(c-APjjqJay)}-ta_T??VNKMf>E<G=b;L6sC"
            "%mK^AtPN;DIC<ssB?c{-pSurke;criXerl{`I#b~bN>i>XYy@>Tnh_xYfGvIxQ4?Nh#LDtVt"
            "2nv`z{6Y~taUDFu})UGwj^&vC_nEvyJOr031<r%3pY02tTNC=3(V!blyud0&Q%2#nEQ_ev`z"
            "&>1c)!MDvzr6e=O<uBO8$|HSq`&q5U#d*<s+u(Ec97R54i=!`@7!&lJnfcD@&=;++rFJC%mE"
            "6T-Ok<Qc<S-m9ako;nB;l?&&LX&1B5(P8W^u{x}ADudd~C?)!QF)puxgey3JFyWxeX&4#xM7"
            "Z^8tX%@|nv)~n}sFo@@Fhej5o$}|RsNzp2kJQ&z+=fYx81;}9XRG9?wwaNq%(ggrSJc5z"),
}


class _Sprite(tuple):
    """Bytes-Zeilen mit Palettenindizes und zugehoeriger RGBA-Palette."""

    def __new__(cls, rows, palette):
        self = super().__new__(cls, rows)
        self.palette = palette       # Index 0 ist transparent
        return self


def _sprite(name):
    """3-Bit-Sprite entpacken -> _Sprite mit eigener Farbpalette."""
    w, h, pal, blob = _PACKED[name]
    if w <= 0 or h <= 0:
        raise ValueError(f"Ungueltige Sprite-Groesse: {name}")
    rgb = bytes.fromhex(pal)
    if len(rgb) % 3 or len(rgb) // 3 > 7:
        raise ValueError(f"Ungueltige Sprite-Palette: {name}")
    palette = ((0, 0, 0, 0),) + tuple(
        tuple(rgb[i:i + 3]) + (255,) for i in range(0, len(rgb), 3))

    raw = zlib.decompress(base64.b85decode(blob))
    stride = (w * 3 + 7) // 8
    if len(raw) != h * stride:
        raise ValueError(f"Ungueltige Sprite-Datenlaenge: {name}")
    rows = []
    for y in range(h):
        value = int.from_bytes(raw[y * stride:(y + 1) * stride], "big")
        row = bytes((value >> (stride * 8 - 3 * (x + 1))) & 7
                    for x in range(w))
        if any(v >= len(palette) for v in row):
            raise ValueError(f"Palette zu klein fuer Sprite: {name}")
        rows.append(row)
    return _Sprite(tuple(rows), palette)


# ---------------------------------------------------------
# Dino-Sprites fuer die Kopfzeilen-Animation, je zwei Phasen, eigene
# Farbpaletten (Neuentwuerfe aus assets/dinos/, Vorlagen: tmp/sprites_png/):
# Bronto 48 x 48, Triceratops/Stego 54 x 38, T-Rex/Ptera 48 x 36
# (Anzeige in doppelter Größe, siehe DINO_SCALE unten)
# ---------------------------------------------------------
BRONTO_SPRITE_1 = _sprite("BRONTO_SPRITE_1")   # Brontosaurus, Phase 1 (schaut nach links)
BRONTO_SPRITE_2 = _sprite("BRONTO_SPRITE_2")   # Brontosaurus, Phase 2 (schaut nach links)
TREX_SPRITE_1 = _sprite("TREX_SPRITE_1")   # T-Rex, Phase 1 (schaut nach links)
TREX_SPRITE_2 = _sprite("TREX_SPRITE_2")   # T-Rex, Phase 2 (schaut nach links)
PTERA_SPRITE_1 = _sprite("PTERA_SPRITE_1")   # Pteranodon, Phase 1 (schaut nach links)
PTERA_SPRITE_2 = _sprite("PTERA_SPRITE_2")   # Pteranodon, Phase 2 (schaut nach links)
TRICERATOPS_SPRITE_1 = _sprite("TRICERATOPS_SPRITE_1")   # Triceratops, Phase 1 (schaut nach links)
TRICERATOPS_SPRITE_2 = _sprite("TRICERATOPS_SPRITE_2")   # Triceratops, Phase 2 (schaut nach links)
STEGO_SPRITE_1 = _sprite("STEGO_SPRITE_1")   # Stegosaurus, Phase 1 (schaut nach links)
STEGO_SPRITE_2 = _sprite("STEGO_SPRITE_2")   # Stegosaurus, Phase 2 (schaut nach links)


# Anzeige-Overrides fuer klassische Shapes mit der Basis-Palette.
# Abweichende eigene Shape-Paletten bleiben vollstaendig unveraendert.
DINO_COLORS = ((0, 0, 0, 0), (0, 210, 106, 255), (0, 132, 99, 255),
               (28, 28, 28, 255))
# Hintergrund (Berge): gleiche Indizes, aber gedaempft, damit die Dinos
# davor stehen und nicht mit der Landschaft verschmelzen.
BERG_COLORS = ((0, 0, 0, 0), (0, 118, 60, 255), (0, 74, 56, 255),
               (14, 20, 18, 255))
# Mittelgrund (Baeume/Straeucher): zwischen Bergen und Dinos
TREE_COLORS = ((0, 0, 0, 0), (0, 172, 88, 255), (0, 106, 78, 255),
               (22, 28, 26, 255))


def _lerp_px(a, b, t):
    """Farbe b mit Anteil t ueber a - ohne dunklen Rand an Transparenz."""
    if a[3] == 0 and b[3] == 0:
        return (0, 0, 0, 0)
    if a[3] == 0:
        return (b[0], b[1], b[2], round(b[3] * (1 - t)))
    if b[3] == 0:
        return (a[0], a[1], a[2], round(a[3] * (1 - t)))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))


def _shift_columns(px, frac):
    """Pixelmatrix horizontal um frac (0 < frac < 1) nach links schieben."""
    if frac <= 0:
        return px
    w = len(px[0])
    out = []
    for row in px:
        out.append([_lerp_px(row[x], row[x + 1] if x + 1 < w else row[x], frac)
                    for x in range(w)])
    return out


def _palette_for(rows, colors=None):
    """Nur klassische Basis-Shapes mit Ebenenfarben ueberschreiben."""
    own = getattr(rows, "palette", DINO_COLORS)
    if colors is None or own != DINO_COLORS:
        return own
    size = max(len(own), len(colors))
    return tuple(colors[i] if i < len(colors) else
                 own[i] if i < len(own) else (0, 0, 0, 0)
                 for i in range(size))


def _flip_sprite(rows):
    """Sprite horizontal spiegeln und dabei seine Palette mitnehmen."""
    flipped = tuple(row[::-1] for row in rows)
    if hasattr(rows, "palette"):
        return _Sprite(flipped, rows.palette)
    return flipped


def _scale_pixels(px, factor):
    """RGBA-Matrix ganzzahlig vergroessern (Nearest Neighbour)."""
    if factor <= 1:
        return px
    out = []
    for row in px:
        big = [pixel for pixel in row for _ in range(factor)]
        out.extend(big.copy() for _ in range(factor))
    return out


def _sprite_png(rows, colors=None):
    """Palettenindex-Sprite -> PNG-Bytes (ein Index = ein Pixel)."""
    palette = _palette_for(rows, colors)
    return _png_pixels([[palette[v] if v < len(palette) else (0, 0, 0, 0)
                         for v in row] for row in rows])


def _dino_spec(name, frames, faces, speed, frame_ms, fly=0):
    """Einen Dino für die Animation beschreiben (Maße aus den Sprite-Zeilen).

    Anzeige in DINO_SCALE-facher Größe (Pixelart, nearest neighbour);
    die Maße w/h/foot sind entsprechend skaliert, damit Grundlinie,
    Flughöhe und Randlogik ohne Sonderfälle stimmen.
    """
    return {
        "name": name,
        "frames": frames,
        "faces": faces,          # Blickrichtung der Zeichnung: "left"/"right"
        "speed": speed,          # Pixel pro Sekunde
        "frame_ms": frame_ms,    # Dauer einer Animationsphase
        "fly": fly,              # > 0: Flughöhe über der Grundlinie in Pixel
        "w": max(len(r) for r in frames[0]) * DINO_SCALE,
        "h": len(frames[0]) * DINO_SCALE,
        "foot": max(i for i, r in enumerate(frames[0]) if any(r)) * DINO_SCALE,
    }


# Reihenfolge = Geschwindigkeit aufsteigend:
# Bronto < Triceratops < Stego < T-Rex < Ptera
DINO_SCALE = 2           # Anzeige: Dinos in doppelter Größe (Pixelart)
DINO_RUNNERS = (
    _dino_spec("Brontosaurus", (BRONTO_SPRITE_1, BRONTO_SPRITE_2),
               "left", speed=11, frame_ms=900),
    _dino_spec("Triceratops", (TRICERATOPS_SPRITE_1, TRICERATOPS_SPRITE_2),
               "left", speed=16, frame_ms=780),
    _dino_spec("Stegosaurus", (STEGO_SPRITE_1, STEGO_SPRITE_2),
               "left", speed=18, frame_ms=700),
    _dino_spec("T-Rex", (TREX_SPRITE_1, TREX_SPRITE_2),
               "left", speed=22, frame_ms=620),
    _dino_spec("Pteranodon", (PTERA_SPRITE_1, PTERA_SPRITE_2),
               "left", speed=44, frame_ms=680, fly="canopy"),
)
DINO_H = max(spec["h"] for spec in DINO_RUNNERS)

# ---------------------------------------------------------
# Side-Scroller-Hintergrund: Berge (Unterkante = Grundlinie)
# ---------------------------------------------------------
BERG1_SPRITE = _sprite("BERG1_SPRITE")   # Bergkette 1
BERG2_SPRITE = _sprite("BERG2_SPRITE")   # Bergkette 2
BERG3_SPRITE = _sprite("BERG3_SPRITE")   # Bergkette 3
BERG4_SPRITE = _sprite("BERG4_SPRITE")   # Felswand

BERG_PANORAMA = (BERG1_SPRITE, BERG2_SPRITE, BERG3_SPRITE, BERG4_SPRITE)

# ---------------------------------------------------------
# Baeume 1x (Reserve fuer einen Vordergrund, Unterkante = Standlinie)
# ---------------------------------------------------------
TANNE_GROSS = _sprite("TANNE_GROSS")   # Tanne, gross
TANNE_KLEIN = _sprite("TANNE_KLEIN")   # Tanne, klein
BAUM_GROSS = _sprite("BAUM_GROSS")   # Laubbaum
STRAUCH_GROSS = _sprite("STRAUCH_GROSS")   # Strauch, gross
STRAUCH_KLEIN = _sprite("STRAUCH_KLEIN")   # Strauch, klein
GRAS = _sprite("GRAS")   # Grasbueschel

# ---------------------------------------------------------
# Baeume 2x (Mittelgrund, eigene Entwuerfe)
# ---------------------------------------------------------
TANNE_GROSS_2X = _sprite("TANNE_GROSS_2X")   # Tanne, gross (2x)
TANNE_KLEIN_2X = _sprite("TANNE_KLEIN_2X")   # Tanne, klein (2x)
BAUM_GROSS_2X = _sprite("BAUM_GROSS_2X")   # Laubbaum (2x)
STRAUCH_GROSS_2X = _sprite("STRAUCH_GROSS_2X")   # Strauch, gross (2x)
STRAUCH_KLEIN_2X = _sprite("STRAUCH_KLEIN_2X")   # Strauch, klein (2x)
GRAS_2X = _sprite("GRAS_2X")   # Grasbueschel (2x)

# ---------------------------------------------------------
# Vegetationsreihen.  Die Zusammenstellung wird bei jedem Start
# zufaellig gewuerfelt (Vorlagen, Reihenfolge und Abstaende);
# Formen duerfen ueber das Kachelende hinausragen und werden dort
# umgebrochen, damit die Kachel nahtlos bleibt.
# ---------------------------------------------------------
TREE_BAND_W = 720        # Kachelbreite der vorderen Reihe
TREE_LIFT = 12           # Standlinie: so viele Pixel ueber der Dino-Grundlinie
TREE_SPEED = 5.8         # px/s

# Hintere Reihe (zwischen Bergen und vorderer Reihe)
TREE_BACK_W = 640
TREE_BACK_LIFT = 24
TREE_BACK_SPEED = 4.8
TREE_BACK_COLORS = ((0, 0, 0, 0), (0, 138, 70, 255), (0, 84, 62, 255),
                    (17, 23, 21, 255))

# Vordergrund (2x-Formen, vor den Dinos auf der Grundlinie)
TREE_FRONT_W = 560
TREE_FRONT_LIFT = 0
TREE_FRONT_SPEED = 11.0


def _make_band(choices, width, gap):
    """Reihe zufaellig zusammenstellen: (Sprite, x) fuer eine Kachel.

    `choices` ist eine Folge von (Sprite, Gewicht); `gap` der Bereich der
    Abstaende zwischen zwei Formen (Pixel).
    """
    sprites = [sprite for sprite, _ in choices]
    weights = [weight for _, weight in choices]
    band, x = [], 0
    while True:
        sprite = random.choices(sprites, weights)[0]
        band.append((sprite, x))
        x += len(sprite[0]) + random.randint(*gap)
        if x >= width:
            return tuple(band)


TREE_BAND = _make_band(
    ((TANNE_GROSS_2X, 1), (TANNE_KLEIN_2X, 3), (BAUM_GROSS_2X, 1),
     (STRAUCH_GROSS_2X, 4), (STRAUCH_KLEIN_2X, 4), (GRAS_2X, 3)),
    TREE_BAND_W, (6, 20))

TREE_BACK_BAND = _make_band(
    ((TANNE_KLEIN_2X, 3), (STRAUCH_GROSS_2X, 3), (STRAUCH_KLEIN_2X, 4),
     (GRAS_2X, 4)),
    TREE_BACK_W, (8, 24))

TREE_FRONT_BAND = _make_band(
    ((GRAS_2X, 4), (STRAUCH_KLEIN_2X, 4), (STRAUCH_GROSS_2X, 3),
     (TANNE_KLEIN_2X, 1)),
    TREE_FRONT_W, (30, 80))

TREE_FRONT_H = max(len(sprite) for sprite, _ in TREE_FRONT_BAND)
TREE_BACK_H = max(len(sprite) for sprite, _ in TREE_BACK_BAND)

BG_SCALE = 2             # Berge 2x vergroessern (ganzzahlig, Pixelart)
BERG_H = max(len(part) for part in BERG_PANORAMA) * BG_SCALE
TREE_H = max(len(sprite) for sprite, _ in TREE_BAND)
BG_GAP = 23              # Bergfuss ueber der Dino-Grundlinie (halber Abstand)
# Platz ueber der Grundlinie: Berge oder Vegetationsreihen - was am hoechsten ist
SCENE_H = max(DINO_H, TREE_LIFT + TREE_H, TREE_BACK_LIFT + TREE_BACK_H,
              TREE_FRONT_LIFT + TREE_FRONT_H, BG_GAP + BERG_H)

# ---------------------------------------------------------
# Versuchsaufbau: Landschaftsbild statt Bergen/Vegetation.  Die Kachel
# wird per Ueberblendung nahtlos gemacht und per Nearest Neighbour so
# skaliert, dass die Bergkette die Flaeche zwischen Oberkante und
# Grundlinie fuellt; vom Quellhimmel bleibt nur ein schmaler Streifen
# oben sichtbar, der Gruenstreifen traegt die Dinos.  Was unten
# uebersteht (Erdrand), schneidet das Canvas ab.
# ---------------------------------------------------------
LANDSCAPE_ORIG_W = 612      # Breite der Quelldatei
LANDSCAPE_ORIG_H = 270      # Hoehe der Quelldatei
LANDSCAPE_GRASS_TOP = 246   # oberste Zeile des gruenen Grasbands im Quellbild
LANDSCAPE_SINK = 2          # Fuesse stehen so viele (Quell-)Pixel im Gras
LANDSCAPE_SKY_CROP = 80     # so viele Quellzeilen Himmel fallen oben weg
LANDSCAPE_TOP_GAP = 3       # Bild ragt so weit oben ueber die Kante
LANDSCAPE_SEAM = 60         # Breite der Ueberblendnaht (Quellspalten)
try:
    _land_px = _load_png_px(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets", "landschaft_endlos.png"))
    _land_px = _make_seamless(_land_px, LANDSCAPE_SEAM)
    LANDSCAPE_PX = _land_px[LANDSCAPE_SKY_CROP:]
except (OSError, ValueError, zlib.error, struct.error):
    LANDSCAPE_PX = None    # Datei fehlt oder unlesbar: Szene ohne Hintergrund

# Baumkachel (Werkzeug: tools/make_tree_tile.py): kontinuierlicher Mix der
# 9 Baeume in Quellmassstab des Landschaftsbilds - wird mit demselben
# Faktor wie die Landschaft skaliert und als eigene Ebene darueber
# gescrollt (Baumfuesse leicht unter der Grundlinie, im Gras).
TREE_TILE_SPEED = 5.8      # Pixel pro Sekunde (wie frueher die Baumreihe)
TREE_TILE_SINK = 3         # Stammfuss so viele Pixel unter der Grundlinie
                           # (Wurzeln im Boden - alle Baeume auf einer Hoehe)
try:
    TREE_TILE_PX = _load_png_px(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets", "baum_kachel.png"))
except (OSError, ValueError, zlib.error, struct.error):
    TREE_TILE_PX = None    # Kachel fehlt oder unlesbar: Ebene entfaellt



class _DinoRunner:
    """Ein Dino auf der Animationsfläche (zwei Phasen, eine Laufrichtung)."""

    def __init__(self, canvas, spec, photos, direction, x, top):
        self.canvas = canvas
        self.spec = spec
        self.dir = direction          # 1 = läuft nach rechts, -1 = nach links
        self.photos = photos          # {1: (Phase1, Phase2), -1: (...)}
        self.x = float(x)
        self.top = top
        self.frame = 0
        self.clock = 0.0
        self.item = canvas.create_image(round(self.x), top, anchor="nw",
                                        image=self.photos[self.dir][0],
                                        tags="dino")

    @property
    def width(self):
        return self.spec["w"]

    def step(self, dt):
        self.x += self.dir * self.spec["speed"] * dt
        self.clock += dt * 1000.0
        if self.clock >= self.spec["frame_ms"]:
            self.clock -= self.spec["frame_ms"]
            self.frame ^= 1
            self.canvas.itemconfigure(self.item,
                                      image=self.photos[self.dir][self.frame])
        self.canvas.coords(self.item, round(self.x), self.top)

    def gone(self, scene_w):
        return self.x > scene_w + 2 or self.x + self.width < -2


class _DinoScene:
    """Animationsfläche im Header.

    Lässt zufällig Dinos von links oder rechts hereinlaufen; sie überqueren
    die Fläche und verschwinden wieder. Jeder Typ kommt höchstens einmal
    gleichzeitig vor, es dürfen also alle vier Arten parallel unterwegs sein.
    Tempo: Brontosaurus < Triceratops < T-Rex < Pteranodon, der Pteranodon
    fliegt oben.
    Ebenen von hinten nach vorn: Bergkette (langsam), Baumreihe
    (schneller), Dinos.  Beide Landschaftsbaender laufen nach links.
    """

    TICK_MS = 40
    MAX_RUNNERS = len(DINO_RUNNERS)   # alle Arten gleichzeitig möglich
    SPAWN_MIN_MS = 1500
    SPAWN_MAX_MS = 4200
    ENTRY_MARGIN = 70
    BG_SPEED = 3.0                # Panorama: Pixel pro Sekunde (langsam)
    BG_SCALE = BG_SCALE           # Berge in doppelter Groesse
    BG_SUBSTEPS = 4               # Zwischenbilder je Pixel (0,25 px = ruckelfrei)

    def __init__(self, parent, width=180, height=40):
        self.w = width
        self.ground_y = height - 4
        self.canvas = tk.Canvas(parent, width=width, height=height,
                                bg=BG, highlightthickness=0)
        self.runners = []
        self._line = None
        self._bg_items = []
        self._bg_x = 0.0
        self._bg_built = None         # (Flaechenbreite, Grundlinie) des Aufbaus
        self._bg_k = -1               # aktuell gezeigtes Zwischenbild
        self._bands = []              # Baumreihe (baut _refresh_bg auf)
        self._refresh_bg()            # baut Hintergrund + Baumreihe auf
        self.spawn_clock = 250        # erster Dino kommt gleich
        self.photos = self._build_photos()
        self.canvas.bind("<Configure>", self._on_resize)
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        self._tick()

    # -- Vorbereitung ------------------------------------------------
    @property
    def dino_h(self):
        return DINO_H

    @property
    def scene_h(self):
        """Platz ueber der Grundlinie, den die Ebenen brauchen."""
        return max(DINO_H, BG_GAP + self._bg_h)

    def _build_photos(self):
        """Beide Phasen jeder Figur in beiden Laufrichtungen vorrendern."""
        photos = {}
        try:
            for spec in DINO_RUNNERS:
                natural_right = spec["faces"] == "right"
                variants = {}
                for direction in (1, -1):
                    frames = spec["frames"]
                    if (direction == 1) != natural_right:
                        frames = [_flip_sprite(f) for f in frames]
                    variants[direction] = tuple(
                        tk.PhotoImage(data=_sprite_png(f)).zoom(
                            DINO_SCALE, DINO_SCALE) for f in frames)
                photos[spec["name"]] = variants
        except tk.TclError:
            print("Hinweis: PNG-Sprites werden von diesem Tk nicht "
                  "unterstützt - Kopfzeilen-Animation ohne Dinos.",
                  file=sys.stderr)
            return {}
        return photos

    def _build_bg(self):
        """Landschaftskachel fuer die Flaeche aufbereiten + Zwischenbilder.

        Der Massstab richtet sich nach der Hoehe: die Bergkette fuellt die
        Flaeche zwischen Oberkante und Grundlinie, der Quellhimmel ist bis
        auf einen schmalen Streifen abgeschnitten.  Horizontal wird zyklisch
        skaliert - die Kachel ist durch die Ueberblendnaht nahtlos.

        Setzt neben den drei Rueckgabewerten auch self._bg_s (Massstab).
        """
        if not LANDSCAPE_PX:
            return [], 0, 0
        band = (LANDSCAPE_GRASS_TOP - LANDSCAPE_SKY_CROP
                + LANDSCAPE_SINK)
        s = (self.ground_y + LANDSCAPE_TOP_GAP) / band
        self._bg_s = s
        px = _scale_to_width(LANDSCAPE_PX,
                             max(8, round(len(LANDSCAPE_PX[0]) * s)))
        try:
            photos = [tk.PhotoImage(data=_png_pixels(
                _shift_columns(px, k / self.BG_SUBSTEPS)))
                for k in range(self.BG_SUBSTEPS)]
        except tk.TclError:
            return [], 0, 0         # Tk ohne PNG-Unterstuetzung
        return photos, len(px[0]), len(px)       # Masse des skalierten Bilds

    @property
    def _bg_y(self):
        """Oberkante des Landschaftsbilds: das Grasband liegt LANDSCAPE_SINK
        (Quell-)Pixel unter der Grundlinie - die Dinos laufen im Gras.
        Da der Massstab an der Flaechenhoehe haengt, ist das genau der
        Betrag, mit dem das Bild oben uebersteht (LANDSCAPE_TOP_GAP)."""
        return (self.ground_y
                - round((LANDSCAPE_GRASS_TOP - LANDSCAPE_SKY_CROP
                         + LANDSCAPE_SINK) * self._bg_s))

    def _layout_bg(self):
        """Panorama so oft kacheln, dass die Flaeche lueckenlos gefuellt ist."""
        for item in self._bg_items:
            self.canvas.delete(item)
        self._bg_items = []
        if not self._bg_photos:
            return
        self._bg_k = -1
        for i in range(self.w // self._bg_w + 2):
            self._bg_items.append(self.canvas.create_image(
                0, self._bg_y, anchor="nw", image=self._bg_photos[0],
                tags="bg"))
        self._restack()
        self._scroll_bg(0.0)

    def _scroll_bg(self, dt):
        """Panorama nach links schieben - in Viertelpixel-Schritten.

        Ganzzahlige Kachel-Abstaende (kein Springen einzelner Kacheln) und
        vorgerenderte Zwischenbilder fuer den Rest: dadurch wandert das Bild
        bei 3 px/s zwoelfmal pro Sekunde weiter statt nur dreimal.
        """
        if not self._bg_items:
            return
        self._bg_x = (self._bg_x + self.BG_SPEED * dt) % self._bg_w
        units = round(self._bg_x * self.BG_SUBSTEPS)
        x0, k = divmod(units, self.BG_SUBSTEPS)
        if k != self._bg_k:
            self._bg_k = k
            for item in self._bg_items:
                self.canvas.itemconfigure(item, image=self._bg_photos[k])
        for i, item in enumerate(self._bg_items):
            self.canvas.coords(item, i * self._bg_w - x0, self._bg_y)

    def _build_band(self, band, width, colors):
        """Vegetationsreihe als ein Bild (unterkantenbuendig)."""
        h = max(len(sprite) for sprite, _ in band)
        px = [[(0, 0, 0, 0)] * width for _ in range(h)]
        for sprite, x0 in band:
            pad = h - len(sprite)
            palette = _palette_for(sprite, colors)
            for y, row in enumerate(sprite):
                for x, index in enumerate(row):
                    if 0 < index < len(palette):
                        # Erst aufloesen, dann komponieren: gleiche Indizes
                        # zweier Shapes koennen verschiedene RGB-Farben haben.
                        px[pad + y][(x0 + x) % width] = palette[index]
        try:
            photo = tk.PhotoImage(data=_png_pixels(px))
        except tk.TclError:
            return None, 0
        return photo, h

    def _band_top(self, band):
        """Oberkante einer Reihe: Standlinie band['lift'] ueber den Dinos."""
        return self.ground_y - band["lift"] + 1 - band["h"]

    def _layout_bands(self):
        """Alle Vegetationsreihen so oft kacheln, dass die Flaeche gefuellt ist."""
        for band in self._bands:
            for item in band["items"]:
                self.canvas.delete(item)
            band["items"] = []
            if not band["photo"]:
                continue
            for _ in range(self.w // band["w"] + 2):
                band["items"].append(self.canvas.create_image(
                    0, self._band_top(band), anchor="nw",
                    image=band["photo"], tags=band["tag"]))
            self._scroll_band(band, 0.0)
        self._restack()

    def _scroll_band(self, band, dt):
        """Reihe nach links schieben - je weiter hinten, desto langsamer."""
        if not band["items"]:
            return
        band["x"] = (band["x"] + band["speed"] * dt) % band["w"]
        x0 = round(band["x"])
        top = self._band_top(band)
        for i, item in enumerate(band["items"]):
            self.canvas.coords(item, i * band["w"] - x0, top)

    def _scroll_bands(self, dt):
        for band in self._bands:
            self._scroll_band(band, dt)

    def _restack(self):
        """Ebenen von hinten nach vorn: Berge, Reihen, Linie, Dinos, Vordergrund."""
        self.canvas.tag_lower("bg")
        self.canvas.tag_raise("trees_back")
        self.canvas.tag_raise("trees")
        self.canvas.tag_raise("ground")
        self.canvas.tag_raise("dino")
        self.canvas.tag_raise("front")

    def _fly(self, spec):
        """Flughoehe ueber der Grundlinie in Pixel ('canopy' = so hoch wie
        moeglich: direkt unter die obere Kante der Animationsflaeche)."""
        if spec["fly"] == "canopy":
            return max(1, self.ground_y - spec["foot"] - 2)
        return spec["fly"]

    def _top_for(self, spec):
        """Oberkante (y) des Sprites bei der aktuellen Grundlinie."""
        foot = spec["foot"]
        fly = self._fly(spec)
        if fly:
            base = max(foot + 1, self.ground_y - fly)
        else:
            base = self.ground_y - 1
        return base - foot

    def _draw_ground(self):
        if self._line is not None:
            self.canvas.delete(self._line)
        self._line = self.canvas.create_line(0, self.ground_y, self.w,
                                             self.ground_y, fill=BORDER,
                                             tags="ground")
        self._restack()

    # -- Steuerung ---------------------------------------------------
    def set_ground(self, y):
        """Grundlinie im Canvas setzen (z. B. auf die Unterkante der Unterzeile)."""
        self.ground_y = int(y)
        self._refresh_bg()
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        for r in self.runners:
            r.top = self._top_for(r.spec)
            self.canvas.coords(r.item, round(r.x), r.top)

    def _refresh_bg(self):
        """Landschaft neu aufbauen, wenn Flaeche/Grundlinie sich veraendert haben.

        Der Massstab des Landschaftsbilds haengt an der Flaechenhoehe
        (Grundlinie), nicht an der Breite - deshalb der Vergleich ueber
        beide Werte.
        """
        key = (self.w, self.ground_y)
        if LANDSCAPE_PX and self._bg_built != key:
            self._bg_photos, self._bg_w, self._bg_h = self._build_bg()
            self._bg_built = key
            self._build_tree_band()

    def _build_tree_band(self):
        """Baumkachel mit dem Massstab der Landschaft skalieren + Ebene setzen.

        Gleicher Faktor wie das Landschaftsbild (self._bg_s): die Baeume
        erscheinen genau so hoch wie die Baeume im Landschaftsbild.  Die
        Ebene laeuft schneller als die Landschaft und langsamer als die
        Dinos (Tiefe); die Baumfuesse stehen lift=0, also 1 Pixel unter
        der Grundlinie, im Gras.
        """
        if not TREE_TILE_PX or not LANDSCAPE_PX:
            self._bands = []
            return
        tile = _scale_to_width(
            TREE_TILE_PX,
            max(8, round(len(TREE_TILE_PX[0]) * self._bg_s)))
        try:
            photo = tk.PhotoImage(data=_png_pixels(tile))
        except tk.TclError:
            self._bands = []
            return
        self._bands = [{"tag": "trees", "photo": photo,
                        "w": len(tile[0]), "h": len(tile), "lift": -TREE_TILE_SINK,
                        "speed": TREE_TILE_SPEED, "x": 0.0, "items": []}]

    def _on_resize(self, event):
        self.w = max(40, event.width)
        self._refresh_bg()
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()

    def _entry_free(self, direction):
        """Ist der Rand frei, an dem der Dino auftauchen soll?"""
        for r in self.runners:
            if direction > 0 and r.x < self.ENTRY_MARGIN:
                return False
            if direction < 0 and r.x + r.width > self.w - self.ENTRY_MARGIN:
                return False
        return True

    def _spawn(self):
        """Nächsten Dino wählen - jeder Typ nur einmal gleichzeitig."""
        if not self.photos or len(self.runners) >= self.MAX_RUNNERS:
            return
        aktiv = {r.spec["name"] for r in self.runners}
        frei = [s for s in DINO_RUNNERS if s["name"] not in aktiv]
        if not frei:
            return
        spec = random.choice(frei)
        # erst die zufällig gewählte Richtung, sonst die andere versuchen
        richtungen = [1, -1]
        random.shuffle(richtungen)
        direction = next((d for d in richtungen if self._entry_free(d)), None)
        if direction is None:
            return
        x = -spec["w"] if direction > 0 else self.w
        self.runners.append(_DinoRunner(self.canvas, spec,
                                        self.photos[spec["name"]],
                                        direction, x, self._top_for(spec)))
        self._restack()          # Vordergrund bleibt vor den Dinos

    def _tick(self):
        dt = self.TICK_MS / 1000.0
        self._scroll_bg(dt)
        self._scroll_bands(dt)
        for r in list(self.runners):
            r.step(dt)
            if r.gone(self.w):
                self.canvas.delete(r.item)
                self.runners.remove(r)
        self.spawn_clock -= self.TICK_MS
        if self.spawn_clock <= 0:
            self._spawn()
            self.spawn_clock = random.randint(self.SPAWN_MIN_MS,
                                             self.SPAWN_MAX_MS)
        self.canvas.after(self.TICK_MS, self._tick)


# ---------------------------------------------------------
# Header
# ---------------------------------------------------------
header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=18, pady=(16, 8))
tk.Label(header, text="🦖", bg=BG, fg=TEXT,
         font=(F(18))).pack(side="left", anchor="s")
title_box = tk.Frame(header, bg=BG)
title_box.pack(side="left", anchor="s", padx=(10, 14))
#                                        ~16 px bis zur Animation
ttk.Label(title_box, text="ARK ASA", style="Header.TLabel").pack(anchor="w")
sub_label = ttk.Label(title_box, text="Client Configuration Manager (CCM)",
                      style="Sub.TLabel")
sub_label.pack(anchor="w")
ttk.Label(header, text="v1.0",
          style="Sub.TLabel").pack(side="right", anchor="s")

# Animationsfläche: Dinos laufen zufällig von links oder rechts herein.
# Das Canvas füllt den freien Platz, die Grundlinie liegt auf der Unterkante
# der Unterzeile (ca. 16 px Abstand zur Schrift links).
dino_scene = _DinoScene(header, width=180, height=SCENE_H + 2)
dino_scene.canvas.pack(side="right", fill="both", expand=True, padx=(0, 10))


def align_dino_ground():
    """Grundlinie der Animation auf die Unterkante der Unterzeile legen."""
    height = dino_scene.canvas.winfo_height()
    if height <= 1:                    # Canvas noch nicht vermessen
        root.after(50, align_dino_ground)
        return
    bottom = (sub_label.winfo_rooty() - dino_scene.canvas.winfo_rooty()
              + sub_label.winfo_height())
    bottom = max(bottom, dino_scene.scene_h + 2)   # Platz fuer alle Ebenen
    dino_scene.set_ground(min(bottom, height - 2))


root.update_idletasks()
align_dino_ground()
root.after(60, align_dino_ground)     # nach dem ersten Mapping nachziehen

divider = tk.Frame(root, bg=BORDER, height=1)
divider.pack(fill="x", padx=18, pady=(6, 12))

body = tk.Frame(root, bg=BG)
body.pack(fill="both", expand=True, padx=18, pady=(0, 16))

# ---------------------------------------------------------
# Karte 1: Neue Sicherung
# ---------------------------------------------------------
card1 = _card(body)
card1.pack(fill="x", pady=(0, 10))
_section_label(card1, "NEUE SICHERUNG")

entry_name = ttk.Entry(card1)
entry_name.grid(row=1, column=0, columnspan=2, sticky="we", padx=14, pady=(8, 4))

warning_label = ttk.Label(card1, text="", style="Warn.TLabel", anchor="w")
warning_label.grid(row=2, column=0, columnspan=2, sticky="we", padx=14)


def validate_name(*args):
    name = entry_name.get()
    if 0 < len(name.strip()) < 10:
        warning_label.config(text="⚠  Der Name muss mindestens 10 Zeichen lang sein.")
    else:
        warning_label.config(text="")


entry_name.bind("<KeyRelease>", validate_name)

btn_create = ttk.Button(card1, text="  Sicherung erstellen", style="Primary.TButton", command=lambda: create_backup(entry_name.get()))
if ICONS:
    btn_create.config(image=ICONS["save"], compound="left")
btn_create.grid(row=3, column=0, columnspan=2, sticky="we", padx=14, pady=(4, 12))
card1.columnconfigure(0, weight=1)

# ---------------------------------------------------------
# Karte 2: Vorhandene Sicherungen
# ---------------------------------------------------------
card2 = _card(body)
card2.pack(fill="x", pady=(0, 10))
_section_label(card2, "VORHANDENE SICHERUNGEN")

backup_var = tk.StringVar(root)


def on_backup_selected(*args):
    selected = backup_var.get()
    if selected:
        # Datum am Anfang ersetzen (YYYY-MM-DD durch heutiges Datum)
        today = datetime.date.today().strftime("%Y-%m-%d")
        # Ersetze altes Datum am Anfang mit dem heutigen Datum
        new_name = re.sub(r'^\d{4}-\d{2}-\d{2}\s+', today + ' ', selected)
        # Zähler auf #1 zurücksetzen (#N durch #1)
        new_name = re.sub(r'#\d+', '#1', new_name)
        # Prüfen, ob Name existiert und ggf. Zähler erhöhen.
        # Achtung: existiert kein '#N' im Namen, darf die Schleife nicht laufen,
        # sonst terminiert re.sub nie und die GUI friert ein.
        base = new_name
        counter = 1
        while os.path.exists(os.path.join(SAVES_DIR, f"{new_name}.zip")):
            counter += 1
            if '#' in base:
                new_name = re.sub(r'#\d+', f'#{counter}', base)
            else:
                new_name = f"{base} #{counter}"
            if counter > 9999:      # Sicherheitsnetz gegen Endlosschleife
                break
        entry_name.delete(0, tk.END)
        entry_name.insert(0, new_name)


backup_dropdown = ttk.Combobox(card2, textvariable=backup_var, state="readonly")
backup_dropdown.grid(row=1, column=0, columnspan=2, sticky="we", padx=14, pady=(8, 8))
backup_var.trace_add("write", on_backup_selected)

btn_open = ttk.Button(card2, text="  Ordner öffnen", command=open_save_dir)
if ICONS:
    btn_open.config(image=ICONS["folder"], compound="left")
btn_open.grid(row=1, column=2, padx=(0, 14), pady=(8, 8), sticky="e")

btn_restore = ttk.Button(card2, text="  Wiederherstellen", command=lambda: restore_backup(backup_var.get()))
if ICONS:
    btn_restore.config(image=ICONS["restore"], compound="left")
btn_restore.grid(row=2, column=0, sticky="we", padx=14, pady=(0, 4))

btn_duplicate = ttk.Button(card2, text="  Duplizieren", command=duplicate_backup)
if ICONS:
    btn_duplicate.config(image=ICONS["copy"], compound="left")
btn_duplicate.grid(row=2, column=1, sticky="we", padx=(14, 14), pady=(0, 4))

btn_info = ttk.Button(
    card2, text="  Backup-Info",
    command=lambda: show_backup_info(
        root, backup_var.get(), SAVES_DIR, BACKUP_INFO_CACHE))
btn_info.grid(row=2, column=2, sticky="e", padx=(0, 14), pady=(0, 4))
card2.columnconfigure(0, weight=1)
card2.columnconfigure(1, weight=1)

# ---------------------------------------------------------
# Karte 3: ARK Client
# ---------------------------------------------------------
card3 = _card(body)
card3.pack(fill="x")
_section_label(card3, "ARK CLIENT")

btn_launch = ttk.Button(card3, text="  ARK starten", command=launch_ark)
if ICONS:
    btn_launch.config(image=ICONS["play"], compound="left")
btn_launch.grid(row=1, column=0, sticky="w", padx=(14, 6), pady=(8, 6))

btn_stop = ttk.Button(card3, text="  ARK beenden", command=stop_ark)
if ICONS:
    btn_stop.config(image=ICONS["stop"], compound="left")
btn_stop.grid(row=1, column=1, sticky="w", padx=(0, 14), pady=(8, 6))

resource_label = ttk.Label(card3, text="●  Systemressourcen: wird geladen …", style="Status.TLabel", foreground=MUTED, anchor="w")
resource_label.grid(row=2, column=0, columnspan=2, sticky="we", padx=14, pady=(0, 12))


# ---------------------------------------------------------
# Automatischer Backup-Namensvorschlag
# ---------------------------------------------------------
def suggest_backup_name():
    today = datetime.date.today().strftime("%Y-%m-%d")
    counter = 1
    while True:
        suggestion = f"{today} #{counter} Backup"
        if not os.path.exists(os.path.join(SAVES_DIR, f"{suggestion}.zip")):
            entry_name.delete(0, tk.END)
            entry_name.insert(0, suggestion)
            break
        counter += 1


# ---------------------------------------------------------
# Prüft ob der ARK Client läuft
# ---------------------------------------------------------
def ark_is_running():
    return bool(_ark_processes())


# ---------------------------------------------------------
# Periodische Updates
# ---------------------------------------------------------
def update_resources():
    running, cpu, ram = _ark_status()
    _set_status_label(running, cpu, ram)
    _detect_ark_exit(running)
    root.after(3000, update_resources)


def update_backup_list():
    try:
        backups = sorted(f[:-4] for f in os.listdir(SAVES_DIR) if f.endswith('.zip'))
    except Exception:
        backups = []
    backup_dropdown['values'] = backups
    if backups:
        backup_var.set(backups[0])


# ---------------------------------------------------------
# Initialisierung
# ---------------------------------------------------------
os.makedirs(SAVES_DIR, exist_ok=True)
create_initial_backup()
update_backup_list()
suggest_backup_name()
update_resources()

root.mainloop()
