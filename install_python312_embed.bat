@echo off
title Python 3.12 embedded Installer

setlocal EnableDelayedExpansion
set "startTime=%time: =0%"

cls
echo -------------------------------------------------------------
echo ******************* Python INSTALL *******************
echo -------------------------------------------------------------
echo.
echo  ::  %time:~0,8%  ::  - Setting up the Embedded Python enviroment
set "EMBED=python"

If Not Exist "%EMBED%\python.exe" (
    echo  ::  %time:~0,8%  ::  - Embedded Python runtime "%EMBED%" not found
	exit /B 1
)

set "CHOME=%CD%"
set "PYTHONHOME=%CHOME%\%EMBED%"
set "PYTHONPATH=%PYTHONHOME%\python312.zip;%PYTHONHOME%;%PYTHONHOME%\Scripts;%PYTHONHOME%\Lib;%PYTHONHOME%\Lib\site-packages"
set "PATH=%PYTHONHOME%;%PYTHONHOME%\Scripts;%CHOME%;%PATH%"

echo.
echo  ::  %time:~0,8%  ::  generate new "%PYTHONHOME%\python312._pth" file
set "pf=%PYTHONHOME%\python312._pth"
echo python312.zip > "%pf%"
echo . >> "%pf%"
echo Scripts >> "%pf%"
rem echo Dlls >> "%pf%"
echo Lib >> "%pf%"
echo Lib\site-packages >> "%pf%"
echo .. >> "%pf%"

echo.
echo  ::  %time:~0,8%  ::  - (Re)install the pip package 
python python\get-pip.py --quiet

echo.
echo  ::  %time:~0,8%  ::  - Updating the pip package 
python -m pip install --upgrade pip --quiet
echo.

echo.
echo  ::  %time:~0,8%  ::  - install python modules
rem  https://github.com/TanixLu/tkinter-embed
pip install --upgrade tkinter-embed --target .\python
rem
pip install --upgrade psutil
echo.

set "endTime=%time: =0%"
set "end=!endTime:%time:~8,1%=%%100)*100+1!"  &  set "start=!startTime:%time:~8,1%=%%100)*100+1!"
set /A "elap=((((10!end:%time:~2,1%=%%100)*60+1!%%100)-((((10!start:%time:~2,1%=%%100)*60+1!%%100), elap-=(elap>>31)*24*60*60*100"
set /A "cc=elap%%100+100,elap/=100,ss=elap%%60+100,elap/=60,mm=elap%%60+100,hh=elap/60+100"
echo.

echo ..................................................... 
echo *** Installation is completed in %hh:~1%%time:~2,1%%mm:~1%%time:~2,1%%ss:~1%%time:~8,1%%cc:~1% . 
echo ..................................................... 
pause
