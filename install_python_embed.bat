@echo off
setlocal EnableDelayedExpansion

rem ---------------------------------------------------------------
rem  ARK ASA - Client Config Save Manager (CCM)
rem  Windows: (Re-)Install der embedded Python-Laufzeit
rem ---------------------------------------------------------------
rem  Holt das offizielle "embeddable package" (Windows, 64 Bit) in ein
rem  geprueftes Download-Verzeichnis, entpackt es nach .\python und
rem  installiert pip, tkinter und psutil.
rem  Eine bereits vorhandene Runtime wird nicht angetastet.
rem ---------------------------------------------------------------

cd /d "%~dp0"

rem ---- Gewuenschte Python-Version (nur hier aendern) ----
set "PYVER=3.15.3"
set "EMBED=python"

set "EMBED_ZIP=python-%PYVER%-embed-amd64.zip"
set "EMBED_URL=https://www.python.org/ftp/python/%PYVER%/%EMBED_ZIP%"
set "GETPIP_URL=https://bootstrap.pypa.io/get-pip.py"

rem ---- pythonXYZ.zip und pythonXYZ._pth aus der Version ableiten (3.15.3 -> 315) ----
for /f "tokens=1,2 delims=." %%a in ("%PYVER%") do set "PYMM=%%a%%b"
set "PYZIP=python%PYMM%.zip"
set "PYPTH=python%PYMM%._pth"

set "startTime=%time: =0%"

title Python %PYVER% embedded Installer
cls
echo -------------------------------------------------------------
echo ******************* Python INSTALL *******************
echo -------------------------------------------------------------
echo.
echo  ::  %time:~0,8%  ::  - Setting up the Embedded Python %PYVER% environment
echo.

rem ---------- 0. Download-Ziel pruefen ----------
rem  Gesucht wird ein vorhandenes, les- und schreibbares Verzeichnis.
rem  Reihenfolge: TEMP -> TMP -> Programmverzeichnis -> User-Temp.
rem  Ein leeres oder ungueltiges TEMP fuehrt NICHT zu einem Pfad wie
rem  "\python-3.15.3-embed-amd64.zip" im Laufwerks-Root.
set "DL_DIR="
set "DL_SRC="
if defined TEMP call :probe_dir "%TEMP%" TEMP
if not defined DL_DIR if defined TMP call :probe_dir "%TMP%" TMP
if not defined DL_DIR call :probe_dir "%CD%" "Programmdir"
if not defined DL_DIR if defined USERPROFILE call :probe_dir "%USERPROFILE%\AppData\Local\Temp" "User-Temp"

if not defined DL_DIR (
    echo.
    echo  ::  %time:~0,8%  ::  ! Kein beschreibbares Download-Verzeichnis gefunden
    echo      Geprueft: TEMP, TMP, "%CD%", User-Temp
    echo      Bitte Schreibrechte bzw. Umgebungsvariablen pruefen.
    echo.
    pause
    exit /B 1
)

echo  ::  %time:~0,8%  ::  - Download directory: "%DL_DIR%"  [source: %DL_SRC%]
if /I not "%DL_SRC%"=="TEMP" (
    echo  ::  %time:~0,8%  ::  - Hinweis: TEMP ist leer oder nicht nutzbar - Ausweichpfad "%DL_DIR%"
)
echo.

rem ---------- 1. Embedded Runtime herunterladen und entpacken ----------
If Not Exist "%EMBED%\python.exe" (
    if not defined DL_DIR (
        echo  ::  %time:~0,8%  ::  ! Download-Verzeichnis nicht gesetzt - Abbruch
        pause
        exit /B 1
    )
    echo  ::  %time:~0,8%  ::  - Installing Embedded Python %PYVER% runtime
    echo  ::  %time:~0,8%  ::  - Download: %EMBED_URL%
    echo  ::  %time:~0,8%  ::  - Target:   "%DL_DIR%\%EMBED_ZIP%"
    if exist "%DL_DIR%\%EMBED_ZIP%" del /f /q "%DL_DIR%\%EMBED_ZIP%" >nul 2>nul
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%EMBED_URL%' -OutFile '%DL_DIR%\%EMBED_ZIP%'"
    If Not Exist "%DL_DIR%\%EMBED_ZIP%" (
        echo.
        echo  ::  %time:~0,8%  ::  ! Download failed.
        echo      Bitte Internetverbindung pruefen oder PYVER anpassen - aktuell: %PYVER%
        echo      URL:    %EMBED_URL%
        echo      Target: "%DL_DIR%\%EMBED_ZIP%"
        echo.
        pause
        exit /B 1
    )
    echo  ::  %time:~0,8%  ::  - Extract into "%CD%\%EMBED%"
    if not exist "%CD%\%EMBED%" md "%CD%\%EMBED%"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath '%DL_DIR%\%EMBED_ZIP%' -DestinationPath '%CD%\%EMBED%' -Force"
    if errorlevel 1 (
        echo.
        echo  ::  %time:~0,8%  ::  ! Extraction failed - "%DL_DIR%\%EMBED_ZIP%"
        echo.
        pause
        exit /B 1
    )
    echo  ::  %time:~0,8%  ::  - Cleanup: "%DL_DIR%\%EMBED_ZIP%"
    del /f /q "%DL_DIR%\%EMBED_ZIP%" >nul 2>nul
) Else (
    echo  ::  %time:~0,8%  ::  - Embedded Python already present in "%CD%\%EMBED%" - skip download
)

rem ---------- 2. Runtime pruefen ----------
If Not Exist "%EMBED%\python.exe" (
    echo  ::  %time:~0,8%  ::  - Embedded Python3 Runtime "%EMBED%" not found
    pause
    exit /B 1
)

rem ---------- 3. Umgebung setzen ----------
set "CHOME=%CD%"
set "PYTHONHOME=%CHOME%\%EMBED%"
set "PYTHONPATH=%PYTHONHOME%\%PYZIP%;%PYTHONHOME%;%PYTHONHOME%\Scripts;%PYTHONHOME%\Lib;%PYTHONHOME%\Lib\site-packages"
set "PATH=%PYTHONHOME%;%PYTHONHOME%\Scripts;%CHOME%;%PATH%"

echo.
echo  ::  %time:~0,8%  ::  - generate new "%PYTHONHOME%\%PYPTH%" file
set "pf=%PYTHONHOME%\%PYPTH%"
(
    rem  Liste der sys.path-Eintraege der embedded Runtime
    echo %PYZIP%
    echo .
    echo Scripts
    echo Lib
    echo Lib\site-packages
    echo ..
) > "%pf%"

rem ---------- 4. get-pip.py bereitstellen ----------
If Not Exist "%EMBED%\get-pip.py" (
    echo  ::  %time:~0,8%  ::  - Download: %GETPIP_URL%
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%GETPIP_URL%' -OutFile '%CD%\%EMBED%\get-pip.py'"
    If Not Exist "%EMBED%\get-pip.py" (
        echo  ::  %time:~0,8%  ::  ! get-pip.py could not be downloaded
        pause
        exit /B 1
    )
)

rem ---------- 5. pip installieren/aktualisieren ----------
echo.
echo  ::  %time:~0,8%  ::  - (Re)install the pip package
python python\get-pip.py --quiet

echo.
echo  ::  %time:~0,8%  ::  - Updating the pip package
python -m pip install --upgrade pip --quiet
echo.

rem ---------- 6. Module installieren ----------
echo.
echo  ::  %time:~0,8%  ::  - install python modules
rem  https://github.com/TanixLu/tkinter-embed
pip install --upgrade tkinter-embed --target .\python
rem
pip install --upgrade psutil
echo.

rem ---------- 7. Kontrolle ----------
echo  ::  %time:~0,8%  ::  - installed runtime:
python -V
python -c "import tkinter, psutil; print('tkinter + psutil OK')"
echo.

set "endTime=%time: =0%"
set "end=!endTime:%time:~8,1%=%%100)*100+1!"  &  set "start=!startTime:%time:~8,1%=%%100)*100+1!"
set /A "elap=((((10!end:%time:~2,1%=%%100)*60+1!%%100)-((((10!start:%time:~2,1%=%%100)*60+1!%%100), elap-=(elap>>31)*24*60*60*100"
set /A "cc=elap%%100+100,elap/=100,ss=elap%%60+100,elap/=60,mm=elap%%60+100,hh=elap/60+100"
echo.

echo ..................................................... 
echo *** Installation of Python %PYVER% (embedded) is completed in %hh:~1%%time:~2,1%%mm:~1%%time:~2,1%%ss:~1%%time:~8,1%%cc:~1% . 
echo ..................................................... 
pause
exit /B 0

rem ===============================================================
rem  Unterprogramme
rem ===============================================================

rem ---------------------------------------------------------------
rem  :probe_dir  <Pfad>  <Quelle>
rem  Setzt DL_DIR und DL_SRC, wenn <Pfad> ein vorhandenes Verzeichnis
rem  ist, das les- und schreibbar ist. Sonst bleiben beide leer.
rem ---------------------------------------------------------------
:probe_dir
set "CAND=%~1"
rem  Leerer Kandidat -> sofort ablehnen (verhindert "\datei.zip" im Root)
if "%CAND%"=="" exit /B 0
rem  Anfuehrungszeichen und Leerzeichen am Rand entfernen
if "%CAND:~-1%"==" " set "CAND=%CAND:~0,-1%"
rem  Abschliessenden Backslash entfernen
if "%CAND:~-1%"=="\" set "CAND=%CAND:~0,-1%"
rem  Laufwerkswurzel "C:" -> "C:\" (sonst zeigt "C:" auf das aktuelle Verzeichnis des Laufwerks)
if "%CAND:~1%"==":" set "CAND=%CAND%\"
if "%CAND%"=="" exit /B 0
rem  Muss ein existierendes Verzeichnis sein (Backslash erzwingt den Test)
if not exist "%CAND%\" exit /B 0
rem  Schreibtest: Datei anlegen, lesen, wieder loeschen
set "PROBE=%CAND%\ccm_probe_!RANDOM!.tmp"
if exist "%PROBE%" del /f /q "%PROBE%" >nul 2>nul
> "%PROBE%" echo ccm probe 2>nul
if not exist "%PROBE%" exit /B 0
for %%s in ("%PROBE%") do if %%~zs LSS 4 (
    del /f /q "%PROBE%" >nul 2>nul
    exit /B 0
)
del /f /q "%PROBE%" >nul 2>nul
if exist "%PROBE%" exit /B 0
rem  Gueltig -> uebernehmen
set "DL_DIR=%CAND%"
set "DL_SRC=%~2"
exit /B 0
