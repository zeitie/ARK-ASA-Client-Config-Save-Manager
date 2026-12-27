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
 │ Header-Animation     │ Fünf Ebenen: Berge (2x, 3 px/s), hintere Vegetation (5,5 px/s), mittlere Vegetation (9 px/s), Dinos,                            │
 │                      │ Vordergrundflora (2x, 15 px/s, vor den Dinos); Dinos laufen zufällig von links oder rechts ein (Bronto <                        │
 │                      │ T-Rex < Ptera, Ptera fliegt auf Baumwipfelhöhe); je zwei Phasen (Bronto 48 x 48, sonst 48 x 36);                                │
 │                      │ Grundlinie = Unterkante der Unterzeile (16 px Abstand zum Untertitel)                                                           │
 ├──────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
 │ Sprite-Daten         │ In ccm.py gepackt (1 Byte je Pixel, zlib + Base85) statt ASCII; PNG-Export/-Import mit tools/sprites.py,                        │
 │                      │ bearbeiten im Zeichenprogramm und zurückpacken                                                                                  │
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
import math
import struct
import base64
import zlib
import shutil
import zipfile
import psutil
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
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
# Animierter Dinosaurier (läuft langsam im Header hin und her)
# ---------------------------------------------------------
# ---------------------------------------------------------
# Sprite-Daten (gepackt): 1 Byte je Pixel, 0 = leer, 1 = G,
# 2 = D, 3 = K; zlib-gepackt + Base85.  Gemeinsame Vorlagen:
#   python3 tools/sprites.py export          # PNGs zum Bearbeiten
#   python3 tools/sprites.py import <png> --apply
# Bildpunkte/Formen werden also nicht mehr als ASCII im Quelltext
# gehalten, sondern hier gepackt und erst zur Laufzeit entpackt.
# ---------------------------------------------------------
_SPRITE_CHARS = ".GDK"
_PACKED = {
    "BRONTO_SPRITE_1": (48, 48,
            "c-rli-4=u(2!v(l{olE=5O)`Gu+v>!bW*<o{6R}uGF0PnsRq`w2rFnPDbP%i<9Yv|!(?>=;1"
            "(!>e+9t<8`cY6{^jrR%L1rTC13?4Lxt5Ceo7R~MKLextRUcBLBxB4EI$z-$9sy2;4i5ee_If"
            "3Sv@6m0Gxx~lrhS~<BOh7v`<R|!M2@`2sCx=AM^X8c7@u15x6fM)blZJ&?P`vHn1hEjUyI<2"
            "U%|hZP@Sz%fAHP"),
    "BRONTO_SPRITE_2": (48, 48,
            "c-rNb(GGwh2t}p)|NmTRY8nXGYHRW4ItL{&3*ntW3_DISV9iWq6$)w;@=D<2?fI8IXtn^@UX"
            "TNCCcy(6b{0O%<6q^z#7_&zp?7riy&%!(&M|3*$V)|eg#phBBc2nyyduEIbA}>Z7NzmGh0&J"
            "9o-$8>^pGnV(mFUk<X$fAea6{s9`InVC)8te%my+2ew$UK8A$0X(+oC2YSO}Y1wi^ch<W=#i"
            "WP4C1nm"),
    "TREX_SPRITE_1": (48, 36,
            "c-pm;Q4+%-2t>ub|D799p&AsLNy$%=c`FF3rAWY{Bm!g+2xLv7tYAiCf$?8ykm2i(e6FB>^H"
            ")EKpA;|uEBMI>ApZrgYek+fI`0(ZOTdZU4ZCH5B7PP$epopaVE&E-&`(X^Cc>DK;#K16QG2P"
            "kHrXN>eofXebe_U?3C4XzgzH{-lAtiKcXsAj!^3g#tVa<J7Pmex{Px-#qrp6{{psXMtP?$*<"
            "~BUrOmzJ|6JU1mdpxurAai$hZ<kbmnCbYi>J9$@l{*EX"),
    "TREX_SPRITE_2": (48, 36,
            "c-pO$SrP*w2t>iY|D7YKaU+0L!5?SpA<d#hYM4d|15XPa^i1Zg!;Z!dlV8Fh!<R=sC+L;0^<"
            "i203Khu8^Oi1GkOnw2Fy{il60lt$am@nRvO@lFfd1%X96Mn9jvWTy&M%tb9SGZjqNk|UWZI_"
            "KWg2+M_qe?C7(7SyQVi624tZ*iLJgS1gMzy4d%-1>wJP_{y9Bs5l;P2PX1|lCj5;R%lZs^wD"
            "k_ah-Q%V4DTmg`|MQr75bOC~77W_Q$G|~VnfM1Ggawf"),
    "PTERA_SPRITE_1": (48, 36,
            "c-rlfOA>@I2n7?~{qL;9XCNjD>Q**ZS>5m|(At9nSDo%$MMY^-U`;M~l2V6%65%W^DAXjt<G"
            "Mc@&?dj83|pgMU?uFzKdg_QltGwBw_~ozivaD`53d#l2;4!E8<_bZKsv|JtA%Q6`}juAw&%1"
            "4&xC=N{bvIV&rWH;^J@jCt<rYbsL{&r6XGcs@?1a1YC^lg-=MRn{_3mOwE;|t1Dg"),
    "PTERA_SPRITE_2": (48, 36,
            "c-rlg!4iZp2ty0`|9{@4p@P(D^{|JXF{e&>i3-@-e+XDtyV8X!7PL^w6o#7BX*CU#^J-Mea("
            "vJ(D-FZflCnJLM6;9)HE8DD;N)yDT^K-E_$9nYX=pNl$rfsz>NOG6&bomIZw^L>Ri>dJXr7P"
            "_Gv5alG#eh1yIhR}->*{Y)OzDQ`WW_}ZoVnFN0YZltX8?cPmA{5^gPCY8Nd6_U%fi(0}2TPu"
            "m"),
    "TRICERATOPS_SPRITE_1": (54, 38,
            "c-rlhK@P+q2t^D3{&yY)3br~zyPITK7}N4V^uuxd?Y9lDAjTVrUto_YG;;{?Z5sg8OuQP@bL"
            "mz>V3&);8X~SdSb>|NWuXxX9n>S{6d|q;WTj<TkMDPG{#6QIOW&0!x|KgcOH4|MTs2CZ2)k4"
            "h22XJ!52!&2%sDpS7jLmp`GxsLsUE?Ep|0$N=UcMnk`7VHZ;z;^N;362d1{!wcYLeAR}Bpn%"
            "aYpmw)OEyA)N*>KFq4~=Q4A+h*_t3+tn~|c={YcHX5n>sHd%zQIN-0h1hz~o%#Us1qUk"),
    "TRICERATOPS_SPRITE_2": (54, 38,
            "c-rlhOA^E&2t<Q@|2vO>s8LkL)hwnLNh*~mpFls)U%w(;K?yfdy1>4okX4~51<GPFQ?)SIQJ"
            "YvK%7~<>2S{K9I89NBB9CkDz@Vm>-hxvSTKhnyv@=yO`Lq<1PMA`y6n+X(^sat}{KB}D7R#Z"
            "WVDb@R6KbYVLm1*wBQ|x}g-(<oYQ!)y3o4<XCJdQjMd>{1?C{2mWOjEcwy`GI^j1*rX)Pkcw"
            "9wFD;e)BI4s}{ATn^?_*l#yR3THQ{ri0=nLH{xLs0T#M4yFAVo+Ih0S9RBj`+}GygN~H_HEE"
            "-n<GUdr&M5~}"),
    "BERG1_SPRITE": (48, 33,
            "c-rlg!4`!e2t;${|Nr?V5`qUkv1#?#RB{JKwCnoES3$Cbx7Jw0D}o|F@YjMH2jBA@E%RpqC4"
            "&2tfFq|8nZ5F<fG`L2+uiU4tbfnnwbAyxx7(j{nz=xht>Uz{+cCB1Y@_&z_xSUPgP(w_H{^o"
            "J2j5|2>!0EAwOtfw3D+NMKPQm6VDOgB1oNg?I^t;ISoGj!389wZSj2Wl&!XeUjmq}qrjfmdr"
            "q%cXO@9OO"),
    "BERG2_SPRITE": (48, 33,
            "c-rlf!47~R3`1S}|NpE5rekgz6AvEj3C-&$g=P8m>l32t0S<@=Zzpmr0m`L8kv39=ftP$k6m"
            "MJ)qhDZ^wi7lMgU&ZN@WyXz?q-%{m@s|iyvStWrNPqft-uc`_>HBQ!*7uAE<-TrQR1`E@pEK"
            "%lJgdpCZp{yr;C-mOt>M8H+59WwATI<6WpDZ;qu6H;Lv8#L-ff@S^@Dd1DO"),
    "BERG3_SPRITE": (48, 33,
            "c-rlf!47~R3`1S}|NpE5rekgz6AvEj3C-&$g=P8m>l32t0S<@=Zzpmr0m`L8kv39=ftP$k6m"
            "MJ)qhDZ^wi7lMgU&ZN@WyXz?q-%{m@s|iyvStWrNPqft-uc`_>HBQ!*7uAE<-TrQR1`E@pEK"
            "%lJgdpCZp{yr;C-mOt>M8H+59WwATI<6WpDZ;qu6H;Lv8#L-ff@S^@Dd1DO"),
    "BERG4_SPRITE": (79, 33,
            "c-rlixnjdG3_}Cr|Nl8QZ|Yb&bqI%6(eVs|wEX$};y(s8mWjWkgz^L{;^+0zyrMKHhJ^j{+5"
            "Ut$P%Asmk3XyExOW^Y5)XV~xrH{f(CR!?N#VKTQZju14fn2ysUx6y$gVC1ZpX8cyLHd%OL+f"
            "`-8M*)KeOd}!f6IK9L(_Hsl@y{b4u3Mm1a3wwl3Oh7+Q4-Va5?R#YHkzTBJI|vF16Q(_^}fY"
            "A6}mIu%-YAE&omq<QzNn6d~1Cv1kzA}=^rG6UyTJm9dk_JRZ2$;xk0f{yKTJI(=U`9(d)3%B"
            "9MP2jr_n8Zb{W@>vw7){zbd%=0GC=VrWsNna!pN6zm(%xz=?`v8IawI6IrcOvcbv2KMLRr?m"
            "i*t}(WO6hDGMB=&a<D4P<|Sp;f)i&N8_u%?XRFB(7Z)G%rb^w0%kP8YM&4$fY+1KPBG7D5j{"
            "*DFbvUkHP#u?Fs2vB5-eO(dzy&2GkXSxZUI=i;_9+`t64WN5=H<-0V@g6Gk&%}gMhq3`+b^f"
            "2U%xRj%la<lC9!UA7ZJWB3J+H"),
    "TANNE_GROSS": (15, 28,
            "c-nQ5Ne;j;2m`_X|DW52EH-U@K_gEPQX-xZj1y)m6OOk`b=B?&$FZ5}p1LC(=Vq$A>W(mMn_"
            "b>iyr1^^LlzpBA^+;Pj7rYQ%9`Pyasf*50n`"),
    "TANNE_KLEIN": (11, 18,
            "c-n=|!3qE{2m(;c|NrMzPIek~hzAJ?08B!|2%Gs>0s8L5#*w`7s{LWsM6U{S>bQ{J9#`Z5{Q"),
    "BAUM_GROSS": (19, 26,
            "c-p<tK@Pwm2t-l%-2cuZSQ25;RXd3bUt)w2*)cQxNX1Me6dp+Ia_o|{NloI9{|S8?ET%{2lI"
            "X002cZgc#P8g_wxaWOgU@II8ZQCx"),
    "STRAUCH_GROSS": (19, 12,
            "c-o!LI}!jO3_?MK``=j;@iVdW&CqNG5UFJpoGjZ8EW5#0Xjql7Z{kC+(VH(A$)nH#Z*c(<"),
    "STRAUCH_KLEIN": (13, 9,
            "c-mEp$q@h`5W-l}f6t=hvF4QwNP-GRVd<{pv!17_M=yUj+GODi10co#m;"),
    "GRAS": (13, 9,
            "c-m#jK@I>Q3<5#Q{{PPgV+_VQb*UsV1{5%1_Iz~xpN@N{o^V?sH2|C"),
    "TANNE_GROSS_2X": (30, 56,
            "c-pm<K@Na02n0*{|DRQwTA&MRh<h`mlZ+Z|O^vB@3zt$RN^pU4mxWlCh(q;&5&n%{Jpysl86"
            "#K1rYXkilrD&HfzF<wY4i|o(&Am6QVTsU(bY4W825lCFShCe-J!-0)b_Y0+vA#$c&UG*7*4E"
            "TIGr>vW^^a{l{upk9JoYL&;6KC&)pP@<%9z5W^#Yk*o@q9`|wZkUyK9vQ3am"),
    "TANNE_KLEIN_2X": (22, 36,
            "c-p0sITFAi48*Ya|9=j#IebwtY!#Flp@P=NK#Z1FQV<pRK)EkdSs}=Zk}8b&K$!&w3hi|jQ{"
            "WXBbVG|rL8#CI@)cIF70=WZ*b4Yw6oRQJX@rUo)F+GxAoli(ERY`;l-K@y=CDTQ+dh<i_yE)"
            "p0|@"),
    "BAUM_GROSS_2X": (38, 52,
            "c-rmNK^A}@2n0|V?tka%Woe2sl}l&+9~)&5DPnD;j+r(=<veq`5@|05>!X5=(9OmusQ~SaLA"
            ";6)tq3$%F=(cOE%j1?QOr*@VHFq^4olkz{lD2)ON@u*E`d_L1OoLLs=fq)4%RrpYv`u~oElF"
            "q$2av=kYP*_h^0O#?~ynD9|pY"),
    "STRAUCH_GROSS_2X": (38, 24,
            "c-qy{K@Pwm2n0af{r{f}Bt}JAxOPuKCL9!z6^<jIBnc>I7rGglpulnx)SGd}8m)ETXtGK<E0"
            "ME?QZ|0A&{4gYkj^qlgZWQZY+gmea9<*U18Qp{Sh1a}o;|i`Ya?3W=mGC*1Fr"),
    "STRAUCH_KLEIN_2X": (26, 18,
            "c-pPdQ4YW$2m{d4-v7=<K%G;5mi3GDC4>NYB%7hI^5}QkVUgZ2<md<8!08U1DlyuxQWEt=s&"
            "zy`{Xfbpn2A~OYj2c^8ECZT0ul"),
    "GRAS_2X": (26, 18,
            "c-nQ(K@I>R2m?TD|Nm!`-4Y6ho|Fj+5ek)<;rRk^k(Ux4Dwxz{0{(LE;c;;)L4Pn;F%hw<y@"
            "&Ra4(geLY@+>+HXePInx13Hx`4Z2%>{*50r&"),
}



def _sprite(name):
    """Gepacktes Sprite entpacken -> Zeilen mit G/D/K/.' (Laufzeitform)."""
    w, h, blob = _PACKED[name]
    raw = zlib.decompress(base64.b85decode(blob))
    return tuple("".join(_SPRITE_CHARS[v] for v in raw[y * w:(y + 1) * w])
                 for y in range(h))


# ---------------------------------------------------------
# Dino-Sprites fuer die Kopfzeilen-Animation, je zwei Phasen (48 x 36,
# Triceratops 54 x 38), Vorlagen: tmp/sprites_png/
# ---------------------------------------------------------
BRONTO_SPRITE_1 = _sprite("BRONTO_SPRITE_1")   # Brontosaurus, Phase 1 (schaut nach links)
BRONTO_SPRITE_2 = _sprite("BRONTO_SPRITE_2")   # Brontosaurus, Phase 2 (schaut nach links)
TREX_SPRITE_1 = _sprite("TREX_SPRITE_1")   # T-Rex, Phase 1 (schaut nach links)
TREX_SPRITE_2 = _sprite("TREX_SPRITE_2")   # T-Rex, Phase 2 (schaut nach links)
PTERA_SPRITE_1 = _sprite("PTERA_SPRITE_1")   # Pteranodon, Phase 1 (schaut nach rechts)
PTERA_SPRITE_2 = _sprite("PTERA_SPRITE_2")   # Pteranodon, Phase 2 (schaut nach rechts)
TRICERATOPS_SPRITE_1 = _sprite("TRICERATOPS_SPRITE_1")   # Triceratops, Phase 1 (schaut nach links)
TRICERATOPS_SPRITE_2 = _sprite("TRICERATOPS_SPRITE_2")   # Triceratops, Phase 2 (schaut nach links)


DINO_COLORS = {"G": (0, 210, 106, 255), "D": (0, 132, 99, 255),
               "K": (28, 28, 28, 255)}
# Hintergrund (Berge): gleiche Palette, aber gedaempft, damit die Dinos
# davor stehen und nicht mit der Landschaft verschmelzen.
BERG_COLORS = {"G": (0, 118, 60, 255), "D": (0, 74, 56, 255),
               "K": (14, 20, 18, 255)}
# Mittelgrund (Baeume/Straeucher): zwischen Bergen und Dinos
TREE_COLORS = {"G": (0, 172, 88, 255), "D": (0, 106, 78, 255),
               "K": (22, 28, 26, 255)}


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


def _scale_rows(rows, factor):
    """Sprite-Zeilen ganzzahlig vergroessern (Nearest Neighbour, Pixelart)."""
    if factor <= 1:
        return rows
    out = []
    for row in rows:
        big = "".join(ch * factor for ch in row)
        out.extend([big] * factor)
    return out


def _sprite_png(rows, colors=None):
    """ASCII-Sprite -> PNG-Bytes (1 Zeichen = 1 Pixel, '.' = transparent)."""
    colors = colors or DINO_COLORS
    return _png_pixels([[colors.get(ch, (0, 0, 0, 0)) for ch in row]
                        for row in rows])


def _dino_spec(name, frames, faces, speed, frame_ms, fly=0):
    """Einen Dino für die Animation beschreiben (Maße aus den Sprite-Zeilen)."""
    return {
        "name": name,
        "frames": frames,
        "faces": faces,          # Blickrichtung der Zeichnung: "left"/"right"
        "speed": speed,          # Pixel pro Sekunde
        "frame_ms": frame_ms,    # Dauer einer Animationsphase
        "fly": fly,              # > 0: Flughöhe über der Grundlinie in Pixel
        "w": max(len(r) for r in frames[0]),
        "h": len(frames[0]),
        "foot": max(i for i, r in enumerate(frames[0]) if r.strip(".")),
    }


# Reihenfolge = Geschwindigkeit aufsteigend: Bronto < Triceratops < T-Rex < Ptera
DINO_RUNNERS = (
    _dino_spec("Brontosaurus", (BRONTO_SPRITE_1, BRONTO_SPRITE_2),
               "left", speed=11, frame_ms=900),
    _dino_spec("Triceratops", (TRICERATOPS_SPRITE_1, TRICERATOPS_SPRITE_2),
               "left", speed=16, frame_ms=780),
    _dino_spec("T-Rex", (TREX_SPRITE_1, TREX_SPRITE_2),
               "left", speed=22, frame_ms=620),
    _dino_spec("Pteranodon", (PTERA_SPRITE_1, PTERA_SPRITE_2),
               "right", speed=44, frame_ms=460, fly="canopy"),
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
TREE_SPEED = 9.0         # px/s

# Hintere Reihe (zwischen Bergen und vorderer Reihe)
TREE_BACK_W = 640
TREE_BACK_LIFT = 24
TREE_BACK_SPEED = 5.5
TREE_BACK_COLORS = {"G": (0, 138, 70, 255), "D": (0, 84, 62, 255),
                    "K": (17, 23, 21, 255)}

# Vordergrund (2x-Formen, vor den Dinos auf der Grundlinie)
TREE_FRONT_W = 560
TREE_FRONT_LIFT = 0
TREE_FRONT_SPEED = 15.0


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
        self._bg_photos, self._bg_w, self._bg_h = self._build_bg()
        self._bg_k = -1               # aktuell gezeigtes Zwischenbild
        self._tree_photo, self._tree_h = self._build_band(
            TREE_BAND, TREE_BAND_W, TREE_COLORS)
        back_photo, self._back_h = self._build_band(
            TREE_BACK_BAND, TREE_BACK_W, TREE_BACK_COLORS)
        front_photo, self._front_h = self._build_band(
            TREE_FRONT_BAND, TREE_FRONT_W, DINO_COLORS)
        self._bands = [
            {"tag": "trees_back", "photo": back_photo, "w": TREE_BACK_W,
             "h": self._back_h, "lift": TREE_BACK_LIFT,
             "speed": TREE_BACK_SPEED, "x": 0.0, "items": []},
            {"tag": "trees", "photo": self._tree_photo, "w": TREE_BAND_W,
             "h": self._tree_h, "lift": TREE_LIFT,
             "speed": TREE_SPEED, "x": 0.0, "items": []},
            {"tag": "front", "photo": front_photo, "w": TREE_FRONT_W,
             "h": self._front_h, "lift": TREE_FRONT_LIFT,
             "speed": TREE_FRONT_SPEED, "x": 0.0, "items": []},
        ]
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
        return max(DINO_H, self._tree_h + TREE_LIFT,
                   self._back_h + TREE_BACK_LIFT,
                   self._front_h + TREE_FRONT_LIFT, BG_GAP + self._bg_h)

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
                        frames = [[r[::-1] for r in f] for f in frames]
                    variants[direction] = tuple(
                        tk.PhotoImage(data=_sprite_png(f)) for f in frames)
                photos[spec["name"]] = variants
        except tk.TclError:
            print("Hinweis: PNG-Sprites werden von diesem Tk nicht "
                  "unterstützt - Kopfzeilen-Animation ohne Dinos.",
                  file=sys.stderr)
            return {}
        return photos

    def _build_bg(self):
        """BERG_PANORAMA nebeneinander zu einem Bild (unterkantenbuendig)."""
        h = max(len(part) for part in BERG_PANORAMA)
        rows = []
        for y in range(h):
            line = ""
            for part in BERG_PANORAMA:
                pad = h - len(part)
                line += part[y - pad] if y >= pad else "." * len(part[0])
            rows.append(line)
        rows = _scale_rows(rows, self.BG_SCALE)          # 2x -> 66 Zeilen
        px = [[BERG_COLORS.get(ch, (0, 0, 0, 0)) for ch in row]
              for row in rows]
        try:
            photos = [tk.PhotoImage(data=_png_pixels(
                _shift_columns(px, k / self.BG_SUBSTEPS)))
                for k in range(self.BG_SUBSTEPS)]
        except tk.TclError:
            return [], 0, 0         # Tk ohne PNG-Unterstuetzung
        return photos, len(rows[0]), len(rows)     # Masse des skalierten Bilds

    @property
    def _bg_y(self):
        """Oberkante des Panoramas: Bergfuss BG_GAP Pixel ueber der Grundlinie."""
        return max(0, self.ground_y - BG_GAP - self._bg_h)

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
        rows = [["."] * width for _ in range(h)]
        for sprite, x0 in band:
            pad = h - len(sprite)
            for y, line in enumerate(sprite):
                for x, ch in enumerate(line):
                    if ch != ".":
                        rows[pad + y][(x0 + x) % width] = ch   # Kachel-Umbruch
        try:
            photo = tk.PhotoImage(data=_sprite_png(["".join(r) for r in rows],
                                                  colors))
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
        """Flughoehe ueber der Grundlinie in Pixel ('canopy' = Baumwipfel)."""
        if spec["fly"] == "canopy":
            return TREE_LIFT + self._tree_h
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
        self._draw_ground()
        self._layout_bg()
        self._layout_bands()
        for r in self.runners:
            r.top = self._top_for(r.spec)
            self.canvas.coords(r.item, round(r.x), r.top)

    def _on_resize(self, event):
        self.w = max(40, event.width)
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
