# ARK ASA – Client Config Save Manager (CCM)

[English](#english) | [Deutsch](#deutsch)

---

## English

A small GUI tool for backing up and restoring **ARK: Survival Ascended client configuration** – save games, characters, maps, mod settings, and config files.

Runs on **Windows and Linux**; backups are interchangeable between both systems.

`Python 3.8+` · `tkinter` · `psutil` · License: [MIT](LICENSE)

![CCM Screenshot](screenshot.png)

---

### Features

- **Backup**: packs `Config`, `DinoExports`, `LocalProfiles`, `SavedArksLocal`, and `SaveGames` from `ShooterGame/Saved` into a ZIP file
- **Restore**: safe restore via a temp directory, including path traversal protection
- **Duplicate** existing backups
- **Backup-Info**: previews players, played maps and active mods from a selected ZIP; mod names, creators, descriptions, icons and dates are resolved online via CFWidget/CurseForge and cached locally
- **Automatic numbering** and date suggestions for new backups
- **Initial backup** is automatically created if the backup folder is empty (skipped when ARK is running at start)
- **Launch ARK** via Steam URI, Proton, or Wine
- **Fully terminate ARK**: also ends hanging residual processes that block restarts
- **Auto-save prompt** after closing the client
- **Live status** of ARK process (CPU load and RAM usage)
- **Self-closing messages**: pure info messages disappear after 10 seconds automatically
- **Single-instance protection**: only one CCM window runs at a time
- **Animated header**: four scrolling layers (landscape, distant vegetation, tree band, foreground flora); ten dinos (brontosaurus, mammoth, carbonemys, stegosaurus, dimetrodon, iguanodon, pachyrhinosaurus, spinosaurus, raptor) randomly run in from either side, pteranodon flies above them (speeds increase in that order, ptera fastest)

---

### Installation

#### Prerequisites

| Component | Version / Note |
|---|---|
| Python | 3.8 or newer (recommended: 3.11+); the embedded setup installs 3.15.3 |
| tkinter | included with Windows Python from python.org; on Windows comes via `tkinter-embed` in the embedded setup |
| psutil | must be installed separately |

#### Windows

Two variants are supported. **Variant A** (embedded Python, recommended) needs no
system Python and no PATH changes – everything stays in the program directory.

**Variant A – embedded Python (recommended)**

1. Double-click **`install_python_embed.bat`**. If `python\python.exe` does not exist,
   the script downloads the official **Windows embeddable package (64-bit)** – currently
   Python **3.15.3** – into a checked download directory and unpacks it into `python/`.
2. It then fetches [`get-pip.py`](https://bootstrap.pypa.io/get-pip.py) (only if missing),
   generates the matching `pythonXYZ._pth`, installs/updates pip and installs the packages
   `tkinter-embed` and `psutil` into `python/`.
3. At the end it prints the installed runtime version (`python -V`) and verifies that
   `tkinter` and `psutil` import cleanly.
4. Done – start via `ccm.bat` (see below). `ccm.bat` puts `python\` and
   `python\Scripts\` in front of `PATH` and always uses the embedded runtime, so no
   system Python is touched.

> **Download directory check:** before downloading, the script verifies that `%TEMP%` is
> an existing directory with read/write access (it creates a probe file, checks it and
> deletes it again). If `%TEMP%` is empty, missing, a file, or not writable, it falls back
> to `%TMP%`, then to the program directory, then to `%USERPROFILE%\AppData\Local\Temp`.
> This prevents the ZIP from being downloaded to an invalid path such as
> `\python-3.15.3-embed-amd64.zip` in a drive root. If no candidate is usable the script
> aborts with a message. The ZIP is deleted again after extraction.
>
> Re-running the script on an existing `python/` folder skips the download and only
> refreshes pip and the modules. The version is set at the top of the script
> (`set "PYVER=3.15.3"`); the download URL follows the pattern
> `https://www.python.org/ftp/python/<VER>/python-<VER>-embed-amd64.zip`.
> Internet access and PowerShell (part of Windows 10/11) are required.

**Variant B – regular Python installation**

1. Install Python from [python.org](https://www.python.org/downloads/windows/) and check
   **"Add python.exe to PATH"** (tkinter is included).
2. In Command Prompt:

   ```bat
   python -m pip install psutil
   ```

3. Done – start via `ccm.bat` (see below). Without a `python/` folder, `ccm.bat`
   falls back to the `python` found in `PATH`.

> Note: The Microsoft Store build of Python does not always include tkinter.
> If `import tkinter` fails, use the installer from python.org (variant B) or the
> embedded setup (variant A).

#### Linux

```bash
# Fedora
sudo dnf install python3-tkinter

# Debian / Ubuntu
sudo apt install python3-tk

# psutil – either system-wide ...
python3 -m pip install --user psutil

# ... or in a virtual environment (used by ccm.sh)
python3 -m venv .venv
. .venv/bin/activate
pip install psutil
```

---

### Starting the Application

#### Windows

Easiest by double-clicking **`ccm.bat`**. The script first changes to its own directory
so that `ccm.ini` and `saves/` are always found, and puts the embedded runtime in
`python\` (if present) in front of `PATH`.

Alternatively, in Command Prompt:

```bat
cd /d C:\Pfad\zu\ARK_CCM
python ccm.py
```

#### Linux

```bash
cd /media/a/Programs/ARK_CCM
./ccm.sh
```

`ccm.sh` activates `.venv` if present and starts the program in the background.

Without script:

```bash
cd /media/a/Programs/ARK_CCM
python3 ccm.py
```

---

### Configuration (`ccm.ini`)

The file is searched for in the **script's directory** (not the current working directory).
`~`, `$HOME`/`${HOME}`, and `%LOCALAPPDATA%` are resolved in paths.

```ini
[SETUP]
; Path per operating system – ccm.py automatically selects the appropriate one.
ShooterGame_Win=C:\Users\YourName\AppData\Local\ShooterGame
ShooterGame_Linux=/media/a/SteamLibrary/steamapps/common/ARK Survival Ascended/ShooterGame

; Fallback if the platform-specific key is missing
ShooterGame=/media/a/SteamLibrary/steamapps/common/ARK Survival Ascended/ShooterGame

[SAVES]
; Base name of the initial backup (without .zip)
initial=initial
; Backup directory, relative to the script directory
dir=saves

[LAUNCH]
; steam | proton | wine
method=steam
; only for method=wine
wine_prefix=~/.wine
```

| Key | Meaning |
|---|---|
| `ShooterGame_Win` / `ShooterGame_Linux` | Path to the `ShooterGame` folder per system |
| `ShooterGame` | Fallback if the system-specific key is empty |
| `initial` | Name of the automatic initial backup |
| `dir` | Backup directory (relative to script or absolute) |
| `method` | `steam` (default), `proton`, or `wine` (Proton/Wine only on Linux) |
| `wine_prefix` | Wine prefix for `method=wine` |

**Launch Methods**

- `steam` – starts via `steam://rungameid/2399830` (both systems)
- `proton` – finds the latest Proton version and starts `ArkAscended.exe` with `STEAM_COMPAT_*` variables
- `wine` – starts `ArkAscended.exe` directly via `wine`/`wine64`

---

### Usage Guide

The interface itself is **German-only**; button and section labels are quoted below as
they appear in the program, with an English gloss in parentheses.

#### Creating a New Backup (**NEUE SICHERUNG**)

1. In the input field of the **NEUE SICHERUNG** card, enter a name (at least
   **10 characters**). On start, `YYYY-MM-DD #N Backup` is automatically suggested.
2. Click **Sicherung erstellen** (Create Backup).

The name is automatically made unique (`Name (2)`, `Name (3)`, etc.).
The ZIP file is saved in the `saves/` folder next to the script.
ARK must be **closed** for this – CCM refuses to back up while an ARK process is
running on **both** systems (on Windows the open files would additionally be locked).

#### Selecting a Backup

The **VORHANDENE SICHERUNGEN** (EXISTING BACKUPS) dropdown lists all ZIPs in `saves/`.
When selected, a new name is suggested: the date is set to **today** and
the counter is reset to `#1` (or incremented if the name already exists).

#### Restoring

1. Select a backup from the dropdown.
2. Click **Wiederherstellen** (Restore).

Process: the ZIP is extracted to a temp directory; after successful extraction,
existing ARK folders are replaced with the extracted files. Errors are reported
in a dialog. Creating an additional backup before restoring is recommended.
ARK must be closed.

#### Duplicating (**Duplizieren**)

Creates a copy of the selected backup as `... (Copy)`.

#### Backup-Info

Shows locally detectable player names, played maps (including the last map played),
and the `ActiveMods` list from the selected ZIP without extracting it. Mod metadata
and icons are loaded online from CFWidget/CurseForge; only numeric mod IDs are sent.
Metadata is cached for 24 hours and icons for seven days, with an offline cache fallback
(cache directory: `backup-info-cache/` in the state directory listed under
[Where is the Data?](#where-is-the-data)).
`ActiveMods` describes the configured list, not proof that every mod was used on every map.

![Backup-Info dialog – overview tab (players anonymized)](screenshot_backup_info.png)

![Backup-Info dialog – mods tab](screenshot_backup_info_mods.png)

#### Open Folder (**Ordner öffnen**)

Opens `saves/` in the file manager (`explorer` on Windows, `xdg-open` on Linux).

#### Launch ARK (**ARK starten**)

Starts the client via the method configured in `ccm.ini`.
After closing, CCM asks if the current configuration should be saved
(filename: `YYYY-MM-DD #N AutoSave`).

#### Fully Terminate ARK (**ARK beenden**)

Sometimes only the ARK window closes while background processes continue running – a restart is then blocked. The **ARK beenden** (Terminate ARK) button cleans this up:

1. CCM identifies **all** ARK processes (`ArkAscended.exe`, `ShooterGame.exe`,
   including Proton/Wine remnants) and lists them with PID.
2. After confirmation, it first attempts a graceful termination (Linux: `SIGTERM`, Windows:
   `TerminateProcess`, 6 second grace period).
3. Anything still running is then forcefully terminated (Linux: `SIGKILL`, Windows:
   `TerminateProcess` again), with an additional 4 seconds.
4. If processes remain, the dialog displays PID and name.

Unsaved game progress will be lost – normally close ARK first if it is still responsive. For this intentional termination, **no**
AutoSave is offered.

The detection is intentionally strict: Only processes that are themselves
`ArkAscended`/`ShooterGame` (name, exe path, or `argv[0]`) are counted – not a
process that merely mentions the ARK path somewhere in its command line. This is
important because Steam runtime wrappers (`srt-bwrap`, `pv-adverb`, `reaper`) carry
the complete game command line as their own arguments – without this rule,
the button would terminate Steam infrastructure. For control, the dialog shows
PID, name, and exe path for each process, and CCM never terminates itself or the
process from which it was started.

#### Status Display

```
●  running | CPU: 391.2% (12.2% total) | RAM: 8.4 GB
○  ARK is not running.
```

Updates every 3 seconds.

- **CPU** – sum across all ARK processes. 100% means one fully utilized CPU (as in `top`/`htop`), so on multi-core systems it can be significantly more than 100%.
- **(...% total)** – share of total performance across all cores (CPU ÷ core count).
- **RAM** – used physical memory (RSS), displayed in GB from 1024 MB.
- The first value after starting ARK is immediately valid; no persistent `0.0%` is shown.

All ARK processes are evaluated, not just the first match. After a crash, sometimes hanging remnants remain (smaller PID, 0% CPU) – if only the first match counted, the running game would permanently show `CPU: 0.0%`.

**Detection under Proton/Wine:** The game is often not named `ArkAscended.exe` there (e.g., process name `GameThread`, exe `wine64-preloader`). CCM recognizes it by the first command line argument (`argv[0]` = `…\ArkAscended.exe`). Steam runtime wrappers like `pv-adverb` or `srt-bwrap` pass the game command line as their own arguments – they are intentionally **not** counted as ARK.

#### Messages

Success and info messages ("Backup ... created", "ARK started via Steam", etc.) have only an **OK** button and **close automatically after 10 seconds**. No click is needed; work can continue immediately – the message does not block. The note below the text counts down the remaining time; `Enter`, `Esc`, or clicking **OK** closes immediately.

Confirmation dialogs ("Really terminate all ARK processes?") and error messages remain until confirmed – a decision is required there.

---

### Where is the Data?

```
ARK_CCM/                 ← Program directory
├── ccm.py               Main program
├── ccm.bat              Start (Windows)
├── ccm.sh               Start (Linux)
├── ccm.ini              Configuration
├── screenshot.png       This image
├── screenshot_backup_info.png       Backup-Info dialog, overview tab
├── screenshot_backup_info_mods.png  Backup-Info dialog, mods tab
├── install_python_embed.bat  Embedded Python setup incl. download (Windows, optional)
├── tools/               Sprite/PNG and development tools
├── assets/extracted/    Extracted dino assets (4-bit, source for tools/pack_dino_assets.py)
├── tests/               Unit and UI tests
├── python/              Embedded Python runtime (Windows, optional, not in repo)
└── saves/               ZIP backups (created automatically)

<ShooterGame>/Saved/     ← ARK folders to back up
├── Config/
├── DinoExports/
├── LocalProfiles/
├── SavedArksLocal/
└── SaveGames/
```

Default paths for `ShooterGame`:

- Windows: `%LOCALAPPDATA%\ShooterGame`
- Linux (Steam/Proton): `~/.steam/steam/steamapps/common/ARK Survival Ascended/ShooterGame`

Settings and cache outside the program directory (single-instance lock and Backup-Info cache):

```
Windows:  %LOCALAPPDATA%\ark-ccm\
Linux:    ~/.local/state/ark-ccm/
├── ccm.lock                 ← single-instance lock (contains the PID)
└── backup-info-cache/       ← mod metadata (24 h) and icons (7 days)
```

The lock file is released when CCM exits; a stale file without a running instance
does not block a new start.

---

### Cross-Platform

- ZIP entries are always written with `/` – a backup created on Windows can be correctly extracted on Linux (and vice versa).
- Older backups with `\` as separator are automatically normalized during restore.
- `saves/` is relative to the script, meaning Windows and Linux can use the same backup folder on a shared partition (e.g., `A:\Programs\ARK_CCM\saves` and `/media/a/Programs/ARK_CCM/saves`).

---

### Header Graphics and Development

The animated header uses ten dinosaur types and several scrolling layers
(landscape, distant vegetation, tree band, foreground flora). Sprite
data is embedded in `ccm.py` as 3-bit palette indices: index 0 is transparent and
indices 1–7 reference up to seven RGB colors in each shape's own palette. Rows are
packed MSB-first with byte padding, then compressed with zlib and Base85.

The four background tiles are also embedded as Base85-encoded PNGs in `ASSET_PNG`.
For normal operation only `ccm.py` and `ccm.ini` are required; `assets/` contains
the source files for the development tools. After changing a tile, refresh the
embedded copy with `python3 tools/embed_assets.py`.

#### Sprite PNG Tools

The sprite tools require Pillow; the application itself does not.

| Tool | Purpose |
|---|---|
| `tools/sprites.py` | Export/import/check the sprites embedded in `ccm.py` (PNG round trip) |
| `tools/pack_sprites.py` | Pack sprite rows back into the embedded 3-bit/Base85 form |
| `tools/extract_assets.py` | Extract assets from a sprite sheet as 4-bit PNGs (7 colors + transparency) |
| `tools/pack_dino_assets.py` | Pack the extracted dinos from `assets/extracted/` into `ccm.py` |
| `tools/embed_assets.py` | Embed the four background PNG tiles into `ccm.py` |
| `tools/make_tree_tile.py` | Build the tree-band tile from the 9 trees |
| `tools/make_vegetation_tiles.py` | Build distant/foreground vegetation tiles from the 4-bit plants/rocks |
| `tools/gen_trees.py` | Generate vegetation shapes/code |
| `tools/anim_test.py` | Visual test bench for the header animation (speed/anim sliders) |

```bash
python3 -m pip install pillow
python3 tools/sprites.py export --scale 12
python3 tools/sprites.py import tmp/sprites_png/BRONTO_SPRITE_1.png --apply
python3 tools/sprites.py check
```

The importer accepts RGB/RGBA images and reduces them to at most seven colors per
shape. Use `--as NAME` to select another target sprite and `--scale N` to specify
the source pixel size.

#### Tests

```bash
python3 -m unittest discover -s tests -v
```

Tk tests are skipped when no display is available.

---

### Troubleshooting

| Problem | Cause / Solution |
|---|---|
| "ARK CCM is already running" | Second instance blocked (single-instance protection). Close the first window. |
| `ModuleNotFoundError: psutil` | `python -m pip install psutil` – or rerun `install_python_embed.bat` (Windows, embedded) |
| `ModuleNotFoundError: tkinter` | Install tkinter package (Linux), use the python.org installer, or run `install_python_embed.bat` (Windows, embedded) |
| `ccm.bat` starts the wrong Python (Windows) | The embedded variant needs `python\python.exe`; otherwise remove `python\` to use the Python from `PATH` |
| "Name must be at least 10 characters long" | Check name length |
| Backup fails, ARK is still running | Close ARK – CCM refuses to back up while an ARK process runs (on Windows files would additionally be locked) |
| ARK cannot be restarted after closing | Window is gone, processes still running → press **ARK beenden** |
| "Process(es) could not be terminated" | Missing permissions: Run CCM as administrator on Windows |
| "ARK installation directory not found" | Check `ShooterGame_Linux` / `ShooterGame_Win` in `ccm.ini` |
| GUI too small / blurry (Windows, 4K) | DPI awareness is active; otherwise check Windows scaling |

For large backups (several hundred MB), the interface briefly blocks during packing – this is normal; there is currently no progress indicator.

---

### License

MIT – see [LICENSE](LICENSE). The file contains the binding English original text and a German translation.

```
MIT License · Copyright (c) 2026 zeitie
```

---

### Note

Unofficial utility tool, not affiliated with Studio Wildcard or Snail Games.
"ARK: Survival Ascended" is a trademark of the respective rights holders.
Before restoring, it is recommended to create an additional backup of the current state.

---

## Deutsch

Ein kleines GUI-Werkzeug zum Sichern und Wiederherstellen der **ARK: Survival Ascended Client-Konfiguration** – Spielstände, Charaktere, Maps, Mod-Einstellungen und Config-Dateien.

Läuft unter **Windows und Linux**, Sicherungen sind zwischen beiden Systemen austauschbar.

`Python 3.8+` · `tkinter` · `psutil` · Lizenz: [MIT](LICENSE)

![CCM Screenshot](screenshot.png)

---

## Funktionen

- **Sichern**: packt `Config`, `DinoExports`, `LocalProfiles`, `SavedArksLocal` und `SaveGames` aus `ShooterGame/Saved` in eine ZIP-Datei
- **Wiederherstellen**: sicherer Restore über ein Temp-Verzeichnis, inkl. Path-Traversal-Schutz
- **Duplizieren** bestehender Sicherungen
- **Backup-Info**: zeigt Spieler, gespielte Karten und ActiveMods aus einer ZIP; Mod-Namen, Creator, Beschreibungen, Icons und Datumswerte werden online über CFWidget/CurseForge aufgelöst und lokal gecacht
- **Automatische Nummerierung** und Datums-Vorschläge für neue Sicherungen
- **Erst-Sicherung** wird automatisch angelegt, wenn der Sicherungsordner leer ist
  (übersprungen, wenn beim Start noch ARK läuft)
- **ARK starten** per Steam-URI, Proton oder Wine
- **ARK vollständig beenden**: beendet auch hängende Restprozesse, die einen Neustart blockieren
- **AutoSave-Angebot** nach dem Beenden des Clients
- **Live-Status** des ARK-Prozesses (CPU-Last und RAM-Bedarf)
- **Selbstschließende Meldungen**: reine Infos verschwinden nach 10 Sekunden von selbst
- **Single-Instance-Schutz**: es läuft immer nur ein CCM-Fenster
- **Animierter Header**: vier scrollende Ebenen (Landschaft, Fernbegrünung, Baumreihe, Vordergrundflora); zehn Dinos (Brontosaurus, Mammut, Carbonemys, Stegosaurus, Dimetrodon, Iguanodon, Pachyrhinosaurus, Spinosaurus, Raptor) laufen zufällig von links oder rechts ein, der Pteranodon fliegt darüber (Tempo steigt in dieser Reihenfolge, Ptera am schnellsten)

---

## Installation

### Voraussetzungen

| Komponente | Version / Hinweis |
|---|---|
| Python | 3.8 oder neuer (empfohlen: 3.11+); das embedded-Setup installiert 3.15.3 |
| tkinter | bei Windows-Python von python.org enthalten; unter Windows liefert es im embedded-Setup `tkinter-embed` |
| psutil | muss zusätzlich installiert werden |

### Windows

Es gibt zwei Wege. **Variante A** (embedded Python, empfohlen) braucht kein
System-Python und keine PATH-Änderung – alles bleibt im Programmverzeichnis.

**Variante A – embedded Python (empfohlen)**

1. **`install_python_embed.bat`** per Doppelklick starten. Ist `python\python.exe`
   nicht vorhanden, lädt das Skript das offizielle **Windows embeddable package
   (64 Bit)** – aktuell Python **3.15.3** – in ein geprüftes Download-Verzeichnis und
   entpackt es nach `python/`.
2. Danach holt es [`get-pip.py`](https://bootstrap.pypa.io/get-pip.py) (nur falls nötig),
   erzeugt die passende `pythonXYZ._pth`, installiert/aktualisiert pip und installiert die
   Pakete `tkinter-embed` und `psutil` nach `python/`.
3. Zum Schluss zeigt es die installierte Laufzeit (`python -V`) und prüft, ob `tkinter`
   und `psutil` sauber importierbar sind.
4. Fertig – Start über `ccm.bat` (siehe unten). `ccm.bat` stellt `python\` und
   `python\Scripts\` vor den `PATH` und nutzt damit immer die embedded Laufzeit;
   ein System-Python wird nicht angefasst.

> **Prüfung des Download-Verzeichnisses:** Vor dem Download prüft das Skript, ob `%TEMP%`
> ein vorhandenes Verzeichnis mit Lese- und Schreibrechten ist (Testdatei anlegen, prüfen,
> löschen). Ist `%TEMP%` leer, nicht vorhanden, eine Datei oder nicht beschreibbar, wird
> automatisch auf `%TMP%`, dann auf das Programmverzeichnis und zuletzt auf
> `%USERPROFILE%\AppData\Local\Temp` ausgewichen. Damit landet die ZIP nie an einem
> ungültigen Pfad wie `\python-3.15.3-embed-amd64.zip` im Laufwerks-Root. Ist kein
> Kandidat nutzbar, bricht das Skript mit einer Meldung ab. Nach dem Entpacken wird die
> ZIP wieder gelöscht.
>
> Ein erneuter Lauf bei vorhandenem `python/` überspringt den Download und aktualisiert
> nur pip und die Module. Die Version steht oben im Skript (`set "PYVER=3.15.3"`); die
> Download-URL folgt dem Muster
> `https://www.python.org/ftp/python/<VER>/python-<VER>-embed-amd64.zip`.
> Benötigt Internetzugang und PowerShell (in Windows 10/11 enthalten).

**Variante B – reguläre Python-Installation**

1. Python von [python.org](https://www.python.org/downloads/windows/) installieren und dabei
   **„Add python.exe to PATH“** anhaken (tkinter ist enthalten).
2. In der Eingabeaufforderung:

   ```bat
   python -m pip install psutil
   ```

3. Fertig – Start über `ccm.bat` (siehe unten). Ohne `python/`-Ordner fällt `ccm.bat`
   auf das `python` aus dem `PATH` zurück.

> Hinweis: Der Microsoft-Store-Build von Python enthält tkinter nicht immer.
> Falls `import tkinter` fehlschlägt, den Installer von python.org (Variante B) oder
> das embedded-Setup (Variante A) verwenden.

### Linux

```bash
# Fedora
sudo dnf install python3-tkinter

# Debian / Ubuntu
sudo apt install python3-tk

# psutil – entweder systemweit ...
python3 -m pip install --user psutil

# ... oder in einer virtuellen Umgebung (so nutzt es ccm.sh)
python3 -m venv .venv
. .venv/bin/activate
pip install psutil
```

---

## Starten

### Windows

Am einfachsten per Doppelklick auf **`ccm.bat`**. Das Skript wechselt zuerst in sein
eigenes Verzeichnis, damit `ccm.ini` und `saves/` immer gefunden werden, und stellt die
embedded Laufzeit in `python\` (falls vorhanden) vor den `PATH`.

Alternativ in der Eingabeaufforderung:

```bat
cd /d C:\Pfad\zu\ARK_CCM
python ccm.py
```

### Linux

```bash
cd /media/a/Programs/ARK_CCM
./ccm.sh
```

`ccm.sh` aktiviert `.venv`, falls vorhanden, und startet das Programm im Hintergrund.

Ohne Skript:

```bash
cd /media/a/Programs/ARK_CCM
python3 ccm.py
```

---

## Konfiguration (`ccm.ini`)

Die Datei wird im **Verzeichnis des Skripts** gesucht (nicht im aktuellen Arbeitsverzeichnis).
`~`, `$HOME`/`${HOME}` und `%LOCALAPPDATA%` werden in Pfaden aufgelöst.

```ini
[SETUP]
; Pfad pro Betriebssystem – ccm.py wählt automatisch den passenden.
ShooterGame_Win=C:\Users\DeinName\AppData\Local\ShooterGame
ShooterGame_Linux=/media/a/SteamLibrary/steamapps/common/ARK Survival Ascended/ShooterGame

; Fallback, falls der plattformspezifische Schlüssel fehlt
ShooterGame=/media/a/SteamLibrary/steamapps/common/ARK Survival Ascended/ShooterGame

[SAVES]
; Basisname der Erst-Sicherung (ohne .zip)
initial=initial
; Sicherungsordner, relativ zum Skriptverzeichnis
dir=saves

[LAUNCH]
; steam | proton | wine
method=steam
; nur bei method=wine
wine_prefix=~/.wine
```

| Schlüssel | Bedeutung |
|---|---|
| `ShooterGame_Win` / `ShooterGame_Linux` | Pfad zum `ShooterGame`-Ordner je System |
| `ShooterGame` | Fallback, wenn der systemspezifische Schlüssel leer ist |
| `initial` | Name der automatischen Erst-Sicherung |
| `dir` | Sicherungsordner (relativ zum Skript oder absolut) |
| `method` | `steam` (Standard), `proton` oder `wine` (Proton/Wine nur unter Linux) |
| `wine_prefix` | Wine-Prefix für `method=wine` |

**Startmethoden**

- `steam` – startet über `steam://rungameid/2399830` (beide Systeme)
- `proton` – sucht die neueste Proton-Version und startet `ArkAscended.exe` mit `STEAM_COMPAT_*`-Variablen
- `wine` – startet `ArkAscended.exe` direkt über `wine`/`wine64`

---

## Bedienungsanleitung

### Neue Sicherung erstellen

1. Im Feld **NEUE SICHERUNG** einen Namen eintragen (mindestens **10 Zeichen**).
   Beim Start wird automatisch `JJJJ-MM-TT #N Backup` vorgeschlagen.
2. Auf **Sicherung erstellen** klicken.

Der Name wird automatisch eindeutig gemacht (`Name (2)`, `Name (3)`, …).
Die ZIP-Datei landet im Ordner `saves/` neben dem Skript.
ARK muss dafür **beendet** sein – CCM lehnt das Sichern auf **beiden** Systemen ab,
solange ein ARK-Prozess läuft (unter Windows wären zusätzlich die Dateien gesperrt).

### Sicherung auswählen

Das Dropdown **VORHANDENE SICHERUNGEN** listet alle ZIPs in `saves/`.
Bei Auswahl wird ein neuer Name vorgeschlagen: das Datum wird auf **heute** gesetzt und
der Zähler auf `#1` zurückgesetzt (bzw. erhöht, wenn der Name schon existiert).

### Wiederherstellen

1. Sicherung im Dropdown wählen.
2. **Wiederherstellen** klicken.

Der Ablauf: ZIP in ein Temp-Verzeichnis entpacken → nach erfolgreichem Entpacken
bestehende ARK-Ordner durch die entpackten Dateien ersetzen. Fehler werden in einem
Dialog gemeldet. Vor dem Wiederherstellen wird eine zusätzliche Sicherung empfohlen.
ARK muss beendet sein.

### Duplizieren

Erzeugt eine Kopie der gewählten Sicherung als `… (Copy)`.

### Backup-Info

Zeigt lokal erkennbare Spielernamen, gespielte Karten (inkl. zuletzt gespielter Karte)
und die `ActiveMods`-Liste aus der gewählten ZIP, ohne sie zu entpacken. Mod-Metadaten
und Icons kommen online von CFWidget/CurseForge; übertragen werden nur numerische
Mod-IDs. Metadaten werden 24 Stunden, Icons sieben Tage gecacht; bei Offline-Betrieb
dient der Cache als Fallback (`backup-info-cache/` im Zustandsverzeichnis, siehe
[Wo liegen die Daten?](#wo-liegen-die-daten)).
`ActiveMods` ist die konfigurierte Liste, kein Nachweis,
dass jede Mod auf jeder Karte verwendet wurde.

![Backup-Info-Dialog – Reiter Übersicht (Spieler anonymisiert)](screenshot_backup_info.png)

![Backup-Info-Dialog – Reiter Mods](screenshot_backup_info_mods.png)

### Ordner öffnen

Öffnet `saves/` im Dateimanager (`explorer` unter Windows, `xdg-open` unter Linux).

### ARK starten

Startet den Client über die in `ccm.ini` konfigurierte Methode.
Nach dem Beenden fragt CCM, ob die aktuelle Konfiguration gesichert werden soll
(Dateiname: `JJJJ-MM-TT #N AutoSave`).

### ARK vollständig beenden

Manchmal schließt sich nur das ARK-Fenster, während im Hintergrund Prozesse
weiterlaufen – ein Neustart ist dann blockiert. Der Button **ARK beenden**
räumt das auf:

1. CCM ermittelt **alle** ARK-Prozesse (`ArkAscended.exe`, `ShooterGame.exe`,
   auch Proton-/Wine-Reste) und listet sie mit PID auf.
2. Nach Bestätigung wird zuerst regulär beendet (Linux: `SIGTERM`, Windows:
   `TerminateProcess`, 6 Sekunden Karenz).
3. Was dann noch läuft, wird hart abgebrochen (Linux: `SIGKILL`, Windows:
   `TerminateProcess` erneut), weitere 4 Sekunden.
4. Bleiben Prozesse übrig, nennt der Dialog PID und Namen.

Nicht gespeicherter Spielfortschritt geht dabei verloren – ARK vorher normal
schließen, wenn es noch reagiert. Für dieses gewollte Beenden wird **kein**
AutoSave angeboten.

Die Erkennung ist bewusst streng: Es zählt nur ein Prozess, der selbst
`ArkAscended`/`ShooterGame` **ist** (Name, Exe-Pfad oder `argv[0]`) – nicht ein
Prozess, der den ARK-Pfad nur irgendwo in seiner Kommandozeile erwähnt. Das ist
wichtig, weil Steam-Runtime-Wrapper (`srt-bwrap`, `pv-adverb`, `reaper`) die
komplette Spiel-Kommandozeile als eigene Argumente tragen – ohne diese Regel
würde der Button Steam-Infrastruktur beenden. Zur Kontrolle zeigt der Dialog zu
jedem Prozess PID, Namen und Exe-Pfad, und CCM beendet nie sich selbst oder den
Prozess, aus dem es gestartet wurde.

### Statusanzeige

```
●  läuft | CPU: 391.2% (12.2% gesamt) | RAM: 8.4 GB
○  ARK läuft nicht.
```

Alle 3 Sekunden aktualisiert.

- **CPU** – Summe über alle ARK-Prozesse. 100 % bedeutet eine voll ausgelastete
  CPU (wie bei `top`/`htop`), auf Mehrkernsystemen daher auch deutlich mehr als 100 %.
- **(… % gesamt)** – Anteil an der Gesamtleistung aller Kerne (CPU ÷ Kernanzahl).
- **RAM** – belegter physischer Speicher (RSS), ab 1024 MB in GB.
- Der erste Wert nach dem Start von ARK ist sofort gültig; es erscheint kein
  dauerhaftes `0.0 %`.

Ausgewertet werden **alle** ARK-Prozesse, nicht nur der erste Treffer. Nach einem
Absturz bleiben manchmal hängende Reste übrig (kleinere PID, 0 % CPU) – würde nur
der erste Treffer zählen, stünde bei laufendem Spiel dauerhaft `CPU: 0.0 %`.

**Erkennung unter Proton/Wine:** Das Spiel heißt dort oft nicht `ArkAscended.exe`
(beispielsweise Prozessname `GameThread`, Exe `wine64-preloader`). CCM erkennt es
am ersten Kommandozeilen-Argument (`argv[0]` = `…\ArkAscended.exe`). Steam-Runtime-
Wrapper wie `pv-adverb` oder `srt-bwrap` übergeben die Spiel-Kommandozeile als
eigene Argumente – sie werden bewusst **nicht** als ARK gewertet.

### Meldungen

Erfolgs- und Hinweismeldungen („Sicherung … wurde erstellt“, „ARK wurde über Steam
gestartet“ …) haben nur einen **OK**-Knopf und **schließen sich nach 10 Sekunden von
selbst**. Ein Klick ist nicht nötig, die Arbeit kann sofort weitergehen – die Meldung
blockiert nicht. Der Hinweis unter dem Text zählt die Restzeit herunter;
`Enter`, `Esc` oder ein Klick auf **OK** schließen sofort.

Rückfragen („Alle ARK-Prozesse wirklich beenden?“) und Fehlermeldungen bleiben stehen,
bis sie bestätigt werden – dort ist eine Entscheidung nötig.

---

## Wo liegen die Daten?

```
ARK_CCM/                 ← Programmverzeichnis
├── ccm.py               Hauptprogramm
├── ccm.bat              Start (Windows)
├── ccm.sh               Start (Linux)
├── ccm.ini              Konfiguration
├── screenshot.png       Dieses Bild
├── screenshot_backup_info.png       Backup-Info-Dialog, Reiter Übersicht
├── screenshot_backup_info_mods.png  Backup-Info-Dialog, Reiter Mods
├── install_python_embed.bat  Embedded-Python-Setup inkl. Download (Windows, optional)
├── tools/               Sprite-/PNG- und Entwicklungswerkzeuge
├── assets/extracted/    Extrahierte Dino-Assets (4-Bit, Quelle für tools/pack_dino_assets.py)
├── tests/               Unit- und UI-Tests
├── python/              Embedded Python-Laufzeit (Windows, optional, nicht im Repo)
└── saves/               ZIP-Sicherungen (wird automatisch angelegt)

<ShooterGame>/Saved/     ← gesicherte ARK-Ordner
├── Config/
├── DinoExports/
├── LocalProfiles/
├── SavedArksLocal/
└── SaveGames/
```

Standardpfade für `ShooterGame`:

- Windows: `%LOCALAPPDATA%\ShooterGame`
- Linux (Steam/Proton): `~/.steam/steam/steamapps/common/ARK Survival Ascended/ShooterGame`

Einstellungen und Cache außerhalb des Programmverzeichnisses (Single-Instance-Sperre
und Backup-Info-Cache):

```
Windows:  %LOCALAPPDATA%\ark-ccm\
Linux:    ~/.local/state/ark-ccm/
├── ccm.lock                 ← Sperrdatei für den Single-Instance-Schutz (enthält die PID)
└── backup-info-cache/       ← Mod-Metadaten (24 h) und Icons (7 Tage)
```

Die Sperre wird beim Beenden von CCM freigegeben; eine übrig gebliebene Datei ohne
laufende Instanz blockiert keinen Neustart.

---

## Plattformübergreifend

- ZIP-Einträge werden immer mit `/` geschrieben – eine unter Windows erstellte Sicherung
  lässt sich unter Linux korrekt entpacken (und umgekehrt).
- Ältere Sicherungen mit `\` als Trenner werden beim Wiederherstellen automatisch normalisiert.
- `saves/` ist relativ zum Skript, d. h. Windows und Linux können auf einer gemeinsamen
  Partition denselben Sicherungsordner nutzen (z. B. `A:\Programs\ARK_CCM\saves` und
  `/media/a/Programs/ARK_CCM/saves`).

---

## Header-Grafiken und Entwicklung

Der animierte Header verwendet zehn Dinosaurierarten und mehrere scrollende Ebenen
(Landschaft, ferne Begrünung, Baumreihe, Vordergrundflora).
Die Sprite-Daten liegen in `ccm.py` als 3-Bit-Palettenindizes vor: Index 0 ist
transparent, die Indizes 1–7 verweisen auf bis zu sieben RGB-Farben in der jeweiligen
Shape-Palette. Zeilen werden MSB-first mit Byte-Padding gepackt und anschließend
mit zlib und Base85 komprimiert.

Die vier Hintergrund-Kacheln sind ebenfalls als Base85-kodierte PNGs in `ASSET_PNG`
eingebettet. Für den normalen Betrieb werden nur `ccm.py` und `ccm.ini` benötigt;
`assets/` enthält die Quelldateien für die Entwicklungswerkzeuge. Nach Änderungen
an einer Kachel aktualisiert `python3 tools/embed_assets.py` die eingebettete Kopie.

### Sprite-PNG-Werkzeuge

Die Sprite-Werkzeuge benötigen Pillow, die Anwendung selbst nicht.

| Werkzeug | Zweck |
|---|---|
| `tools/sprites.py` | Export/Import/Prüfung der in `ccm.py` eingebetteten Sprites (PNG-Rundreise) |
| `tools/pack_sprites.py` | Sprite-Zeilen zurück in die eingebettete 3-Bit-/Base85-Form packen |
| `tools/extract_assets.py` | Assets aus einem Sprite-Sheet als 4-Bit-PNGs extrahieren (7 Farben + Transparenz) |
| `tools/pack_dino_assets.py` | Die extrahierten Dinos aus `assets/extracted/` in `ccm.py` packen |
| `tools/embed_assets.py` | Die vier Hintergrund-PNG-Kacheln in `ccm.py` einbetten |
| `tools/make_tree_tile.py` | Baumreihen-Kachel aus den 9 Bäumen erzeugen |
| `tools/make_vegetation_tiles.py` | Fern-/Vordergrund-Kacheln aus den 4-Bit-Pflanzen/Felsen erzeugen |
| `tools/gen_trees.py` | Vegetationsformen/Code erzeugen |
| `tools/anim_test.py` | Sichtprüfung der Header-Animation (Drehregler für Tempo/Animation) |

```bash
python3 -m pip install pillow
python3 tools/sprites.py export --scale 12
python3 tools/sprites.py import tmp/sprites_png/BRONTO_SPRITE_1.png --apply
python3 tools/sprites.py check
```

Der Import akzeptiert RGB-/RGBA-Bilder und reduziert sie auf höchstens sieben Farben
pro Shape. Mit `--as NAME` wird ein anderes Ziel-Sprite gewählt, mit `--scale N`
die Pixelgröße der Vorlage angegeben.

### Tests

```bash
python3 -m unittest discover -s tests -v
```

Tk-Tests werden übersprungen, wenn kein Display verfügbar ist.

---

## Fehlerbehebung

| Problem | Ursache / Lösung |
|---|---|
| „ARK CCM läuft bereits“ | Zweite Instanz blockiert (Single-Instance-Schutz). Erstes Fenster schließen. |
| `ModuleNotFoundError: psutil` | `python -m pip install psutil` – oder `install_python_embed.bat` erneut ausführen (Windows, embedded) |
| `ModuleNotFoundError: tkinter` | tkinter-Paket nachinstallieren (Linux), python.org-Installer nutzen oder `install_python_embed.bat` (Windows, embedded) |
| `ccm.bat` startet das falsche Python (Windows) | Für die embedded-Variante muss `python\python.exe` existieren; sonst `python\` entfernen, damit das Python aus dem `PATH` genutzt wird |
| „Name muss mindestens 10 Zeichen lang sein“ | Namenslänge prüfen |
| Sicherung schlägt fehl, ARK läuft noch | ARK beenden – unter Windows sind offene Dateien gesperrt |
| ARK lässt sich nach dem Schließen nicht neu starten | Fenster ist weg, Prozesse laufen weiter → **ARK beenden** drücken |
| „Prozess(e) konnten nicht beendet werden“ | Rechte fehlen: CCM unter Windows als Administrator starten |
| „ARK-Installationsverzeichnis nicht gefunden“ | `ShooterGame_Linux` / `ShooterGame_Win` in `ccm.ini` prüfen |
| GUI zu klein / unscharf (Windows, 4K) | DPI-Awareness ist aktiv; sonst Windows-Skalierung prüfen |

Bei großen Sicherungen (mehrere Hundert MB) blockiert die Oberfläche während des Packens
kurzzeitig – das ist normal, es gibt noch keine Fortschrittsanzeige.

---

## Lizenz

MIT – siehe [LICENSE](LICENSE). Die Datei enthält den verbindlichen englischen
Originaltext und eine deutsche Übersetzung.

```
MIT License · Copyright (c) 2026 zeitie
```

---

## Hinweis

Inoffizielles Hilfswerkzeug, nicht mit Studio Wildcard oder Snail Games verbunden.
„ARK: Survival Ascended“ ist ein Markenzeichen der jeweiligen Rechteinhaber.
Vor dem Wiederherstellen empfiehlt sich eine zusätzliche Sicherung des aktuellen Zustands.
