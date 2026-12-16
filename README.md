# ARK ASA – Client Config Save Manager (CCM)

Ein kleines GUI-Werkzeug zum Sichern und Wiederherstellen der **ARK: Survival Ascended Client-Konfiguration** – Spielstände, Charaktere, Maps, Mod-Einstellungen und Config-Dateien.

Läuft unter **Windows und Linux**, Sicherungen sind zwischen beiden Systemen austauschbar.

`Python 3.8+` · `tkinter` · `psutil` · Lizenz: [MIT](LICENSE)

![CCM Screenshot](screenshot.png)

---

## Funktionen

- **Sichern**: packt `Config`, `DinoExports`, `LocalProfiles`, `SavedArksLocal` und `SaveGames` aus `ShooterGame/Saved` in eine ZIP-Datei
- **Wiederherstellen**: sicherer Restore über ein Temp-Verzeichnis, inkl. Path-Traversal-Schutz
- **Duplizieren** bestehender Sicherungen
- **Automatische Nummerierung** und Datums-Vorschläge für neue Sicherungen
- **Erst-Sicherung** wird automatisch angelegt, wenn der Sicherungsordner leer ist
- **ARK starten** per Steam-URI, Proton oder Wine
- **ARK vollständig beenden**: beendet auch hängende Restprozesse, die einen Neustart blockieren
- **AutoSave-Angebot** nach dem Beenden des Clients
- **Live-Status** des ARK-Prozesses (CPU-Last und RAM-Bedarf)
- **Selbstschließende Meldungen**: reine Infos verschwinden nach 10 Sekunden von selbst
- **Single-Instance-Schutz**: es läuft immer nur ein CCM-Fenster

---

## Installation

### Voraussetzungen

| Komponente | Version / Hinweis |
|---|---|
| Python | 3.8 oder neuer (empfohlen: 3.11+) |
| tkinter | bei Windows-Python von python.org enthalten |
| psutil | muss zusätzlich installiert werden |

### Windows

1. Python von [python.org](https://www.python.org/downloads/windows/) installieren und dabei
   **„Add python.exe to PATH“** anhaken (tkinter ist enthalten).
2. In der Eingabeaufforderung:

   ```bat
   python -m pip install psutil
   ```

3. Fertig – Start über `ccm.bat` (siehe unten).

> Hinweis: Der Microsoft-Store-Build von Python enthält tkinter nicht immer.
> Falls `import tkinter` fehlschlägt, den Installer von python.org verwenden.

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
eigenes Verzeichnis, damit `ccm.ini` und `saves/` immer gefunden werden.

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
ARK muss dafür **beendet** sein – unter Windows sind sonst Dateien gesperrt.

### Sicherung auswählen

Das Dropdown **VORHANDENE SICHERUNGEN** listet alle ZIPs in `saves/`.
Bei Auswahl wird ein neuer Name vorgeschlagen: das Datum wird auf **heute** gesetzt und
der Zähler auf `#1` zurückgesetzt (bzw. erhöht, wenn der Name schon existiert).

### Wiederherstellen

1. Sicherung im Dropdown wählen.
2. **Wiederherstellen** klicken.

Der Ablauf: ZIP in ein Temp-Verzeichnis entpacken → alte ARK-Ordner löschen → neue Dateien
verschieben. Schlägt etwas fehl, erscheint ein Fehlerdialog statt eines halbfertigen Zustands.
ARK muss beendet sein.

### Duplizieren

Erzeugt eine Kopie der gewählten Sicherung als `… (Copy)`.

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

---

## Plattformübergreifend

- ZIP-Einträge werden immer mit `/` geschrieben – eine unter Windows erstellte Sicherung
  lässt sich unter Linux korrekt entpacken (und umgekehrt).
- Ältere Sicherungen mit `\` als Trenner werden beim Wiederherstellen automatisch normalisiert.
- `saves/` ist relativ zum Skript, d. h. Windows und Linux können auf einer gemeinsamen
  Partition denselben Sicherungsordner nutzen (z. B. `A:\Programs\ARK_CCM\saves` und
  `/media/a/Programs/ARK_CCM/saves`).

---

## Fehlerbehebung

| Problem | Ursache / Lösung |
|---|---|
| „ARK CCM läuft bereits“ | Zweite Instanz blockiert (Single-Instance-Schutz). Erstes Fenster schließen. |
| `ModuleNotFoundError: psutil` | `python -m pip install psutil` |
| `ModuleNotFoundError: tkinter` | tkinter-Paket nachinstallieren (Linux) bzw. python.org-Installer nutzen |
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

## Hinweis

Inoffizielles Hilfswerkzeug, nicht mit Studio Wildcard oder Snail Games verbunden.
„ARK: Survival Ascended“ ist ein Markenzeichen der jeweiligen Rechteinhaber.
Vor dem Wiederherstellen empfiehlt sich eine zusätzliche Sicherung des aktuellen Zustands.
