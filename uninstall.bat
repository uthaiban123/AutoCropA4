@echo off
REM End-user uninstaller: remove the right-click menu and delete files.
setlocal

set "DEST=%LOCALAPPDATA%\AutoCrop"

if exist "%DEST%\AutoCrop.exe" (
    echo Removing right-click menu ...
    "%DEST%\AutoCrop.exe" --unregister
)

echo Deleting "%DEST%" ...
if exist "%DEST%" rmdir /S /Q "%DEST%"

echo.
echo Uninstalled.
pause
