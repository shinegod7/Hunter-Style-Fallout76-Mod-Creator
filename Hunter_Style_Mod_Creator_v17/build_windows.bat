@echo off
setlocal
cd /d "%~dp0"

if not exist ".build_venv\Scripts\python.exe" (
    py -3 -m venv .build_venv
    if errorlevel 1 goto failed
)

".build_venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".build_venv\Scripts\python.exe" -m pip install --upgrade "pyinstaller==6.22.3"
if errorlevel 1 goto failed

if not exist "Tools\Archive2\Archive2.exe" (
    echo Missing Tools\Archive2\Archive2.exe
    pause
    exit /b 1
)

if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

".build_venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --optimize 2 --name "Hunter Style Mod Creator" --icon "Resources\HunterStyle.ico" --version-file "version_info.txt" --contents-directory "_internal" --exclude-module unittest --exclude-module test --exclude-module idlelib --exclude-module pydoc --exclude-module doctest --exclude-module ensurepip --exclude-module tkinter.test main.py
if errorlevel 1 goto failed

set "APP=dist\Hunter Style Mod Creator"
if not exist "%APP%\Output" mkdir "%APP%\Output"
if not exist "%APP%\Presets" mkdir "%APP%\Presets"
if exist "%APP%\Tools" rmdir /s /q "%APP%\Tools"
if exist "%APP%\Resources" rmdir /s /q "%APP%\Resources"
xcopy "Tools" "%APP%\Tools" /E /I /Y >nul
if errorlevel 1 goto failed
xcopy "Resources" "%APP%\Resources" /E /I /Y >nul
if errorlevel 1 goto failed

".build_venv\Scripts\python.exe" "expand_base_library.py" "%APP%"
if errorlevel 1 goto failed

rem The application is English-only. Remove unused Tcl/Tk translations and timezone databases.
".build_venv\Scripts\python.exe" "prune_python_data.py" "%APP%"
if errorlevel 1 goto failed

".build_venv\Scripts\python.exe" -c "from pathlib import Path; import sys; p=Path(sys.argv[1]); exts={'.zip','.7z','.rar','.pyz','.tar','.gz','.bz2','.xz','.cab','.iso'}; bad=[x for x in p.rglob('*') if x.is_file() and x.suffix.lower() in exts]; print('Nested archives:', bad); sys.exit(1 if bad else 0)" "%APP%"
if errorlevel 1 goto failed

echo.
echo Build complete: %APP%\Hunter Style Mod Creator.exe
echo Distribution folder: %APP%
echo Python modules are bundled in the executable. No external PYZ archive is created.
echo The application folder is ready for manual packaging.
echo.
pause
exit /b 0

:failed
echo Build failed. The previous release has not been changed.
pause
exit /b 1
