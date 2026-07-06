@echo off
echo ====================================================
echo  Goat Farm Manager - Windows 7 32-bit Builder
echo ====================================================
echo.

set PY_DIR=%~dp0python38_32_env
set INSTALLER=python-3.8.10.exe

echo [1/4] Downloading Python 3.8 32-bit...
if not exist "%INSTALLER%" powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.8.10/python-3.8.10.exe' -OutFile '%INSTALLER%'"

echo [2/4] Installing Python locally...
if not exist "%PY_DIR%\python.exe" start /wait %INSTALLER% /quiet InstallAllUsers=0 PrependPath=0 Include_test=0 TargetDir="%PY_DIR%"

echo [3/4] Installing required libraries...
"%PY_DIR%\python.exe" -m pip install --upgrade pip
"%PY_DIR%\python.exe" -m pip install customtkinter pyinstaller

echo [4/4] Building the 32-bit executable...
"%PY_DIR%\Scripts\pyinstaller.exe" --noconfirm --onedir --windowed --name "GoatFarmManager_Win7_32bit_FAST" --add-data "database;database" --add-data "modules;modules" --collect-data customtkinter main.py

echo.
echo ====================================================
echo Build Complete!
echo You can find GoatFarmManager_Win7_32bit_FAST folder inside the dist folder.
echo ====================================================
