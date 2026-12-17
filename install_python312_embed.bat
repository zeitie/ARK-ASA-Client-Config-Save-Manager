@echo off
setlocal EnableDelayedExpansion

rem ---------------------------------------------------------------
rem  ARK ASA - Client Config Save Manager (CCM)
rem  Windows: (Re-)Install der embedded Python-Laufzeit
rem ---------------------------------------------------------------
rem  Holt das offizielle "embeddable package" (Windows, 64 Bit) nach
rem  %TEMP%, entpackt es nach .\python und installiert pip, tkinter
rem  und psutil. Eine bereits vorhandene Runtime wird nicht angetastet.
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

rem ---------- 1. Embedded Runtime herunterladen und entpacken ----------
If Not Exist "%EMBED%\python.exe" (
    echo  ::  %time:~0,8%  ::  - Installing Embedded Python %PYVER% runtime
    echo  ::  %time:~0,8%  ::  - Download: %EMBED_URL%
    if exist "%TEMP%\%EMBED_ZIP%" del /f /q "%TEMP%\%EMBED_ZIP%"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%EMBED_URL%' -OutFile '%TEMP%\%EMBED_ZIP%'"
    If Not Exist "%TEMP%\%EMBED_ZIP%" (
        echo.
        echo  ::  %time:~0,8%  ::  ! Download failed.
        echo      Bitte Internetverbindung pruefen oder PYVER anpassen - aktuell: %PYVER%
        echo      URL: %EMBED_URL%
        echo.
        pause
        exit /B 1
    )
    echo  ::  %time:~0,8%  ::  - Extract into "%CD%\%EMBED%"
    if not exist "%CD%\%EMBED%" md "%CD%\%EMBED%"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath '%TEMP%\%EMBED_ZIP%' -DestinationPath '%CD%\%EMBED%' -Force"
    if errorlevel 1 (
        echo.
        echo  ::  %time:~0,8%  ::  ! Extraction failed - "%TEMP%\%EMBED_ZIP%"
        echo.
        pause
        exit /B 1
    )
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
> "%pf%" echo %PYZIP%
>>"%pf%" echo .
>>"%pf%" echo Scripts
>>"%pf%" echo Lib
>>"%pf%" echo Lib\site-packages
>>"%pf%" echo ..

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
