@echo off
rem Double-click: renders the 2 small test images. render_all.bat calls this file with --all.
setlocal
cd /d "%~dp0"
set "MODE=%~1"
if "%MODE%"=="" set "MODE=--test"

set "BLENDER="
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender*") do if exist "%%~D\blender.exe" set "BLENDER=%%~D\blender.exe"
if defined BLENDER goto found
where blender >nul 2>nul
if not errorlevel 1 set "BLENDER=blender"
if defined BLENDER goto found

echo Blender was not found in Program Files.
echo Drag blender.exe into this window and press Enter:
set /p "BLENDER="
if not defined BLENDER goto failed
set "BLENDER=%BLENDER:"=%"

:found
echo Using: %BLENDER%
echo Rendering, please wait. Messages are also saved in render_log.txt
"%BLENDER%" -b --python build.py -- %MODE% > render_log.txt 2>&1
if errorlevel 1 goto failed
findstr /b "Blender BUILT RENDERED SAVED TOTAL WARNING" render_log.txt
echo.
echo DONE. Opening the images folder.
if "%MODE%"=="--test" (start "" "renders\test") else (start "" "renders")
pause
exit /b 0

:failed
echo.
echo Something went wrong. Please send render_log.txt to Claude.
pause
exit /b 1
