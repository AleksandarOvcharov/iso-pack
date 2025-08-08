@echo off
REM Build executable with PyInstaller
pyinstaller --onefile --windowed --name isopack-x64 main.py

REM Delete the .spec file
del IsoPack.spec

REM Remove the build folder quietly
rmdir /s /q build

echo Build completed successfully.
pause
