@echo off
rem ARK ASA - Client Configuration Manager (CCM) - Windows-Start
rem Arbeitsverzeichnis auf das Skriptverzeichnis setzen (Shortcut-sicher)

cd /d "%~dp0"
set PATH=%CD%\python;%CD%\python\Scripts;%PATH%

python ccm.py
if errorlevel 1 (
    echo.
    echo Fehler beim Start. Moegliche Ursachen:
    echo   - Python 3 nicht installiert / nicht im PATH
    echo   - psutil fehlt  ^(installieren mit: python -m pip install psutil^)
    echo.
    pause
)
