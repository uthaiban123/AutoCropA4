@echo off
REM Build AutoCrop.exe as a single windowed executable.
setlocal

echo [1/2] Installing build dependencies...
python -m pip install -r requirements-dev.txt || goto :error

echo [2/2] Building AutoCrop.exe with PyInstaller...
python -m PyInstaller --noconfirm autocrop.spec || goto :error

echo.
echo Done. Executable is at: dist\AutoCrop.exe
goto :eof

:error
echo.
echo Build failed.
exit /b 1
