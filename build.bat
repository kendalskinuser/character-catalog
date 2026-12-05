@echo off
rem Builds CharacterCatalog.exe and a zip for users. Needs Windows and Python 3.10+.
cd /d "%~dp0"

echo [1/4] Installing build tools...
python -m pip install pyinstaller pillow || goto error

echo [2/4] Running tests...
python -B -m unittest discover -s tests -t . || echo WARNING: some tests failed

echo [3/4] Building the program...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name CharacterCatalog gui_main.py || goto error

echo [4/4] Packing...
if not exist release mkdir release
copy /y packaging\CharacterCatalog-offline.bat dist\ >nul || goto error
copy /y packaging\README.txt dist\ >nul || goto error
powershell -NoProfile -Command "Compress-Archive -Force -Path 'dist\*' -DestinationPath 'release\CharacterCatalog-windows.zip'" || goto error

echo.
echo Done: release\CharacterCatalog-windows.zip
pause
exit /b 0

:error
echo.
echo Build failed. See the message above.
pause
exit /b 1
