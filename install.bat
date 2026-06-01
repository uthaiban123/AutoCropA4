@echo off
REM End-user installer: copy AutoCrop.exe into LOCALAPPDATA and register the
REM right-click "Auto Crop" menu. No admin rights required.
setlocal

set "SRC=%~dp0AutoCrop.exe"
set "DEST=%LOCALAPPDATA%\AutoCrop"

if not exist "%SRC%" (
    echo Could not find AutoCrop.exe next to this script.
    echo Place install.bat and AutoCrop.exe in the same folder.
    pause
    exit /b 1
)

echo Installing to "%DEST%" ...
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "%SRC%" "%DEST%\AutoCrop.exe" >nul || (echo Copy failed.& pause & exit /b 1)

echo Registering right-click menu ...
"%DEST%\AutoCrop.exe" --register

echo.
echo Installed. Right-click a JPG/PNG and choose "Auto Crop".
echo (On Windows 11 it may be under "Show more options".)
pause
