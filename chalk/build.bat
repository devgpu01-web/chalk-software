@echo off
REM STEP 2 of 2. Builds dist\Chalk\Chalk.exe
cd /d "%~dp0"
call venv\Scripts\activate
if not exist core\migrations\0001_initial.py (echo STOP: run setup_windows.bat first & exit /b 1)
findstr /C:"PASTE_PUBLIC_KEY_HERE" core\licensing.py >nul && (echo STOP: run setup_windows.bat first & exit /b 1)
pip install pyinstaller
set DJANGO_SETTINGS_MODULE=config.desktop_settings
pyinstaller --noconfirm --clean --name Chalk --noconsole ^
  --add-data "core\templates;core\templates" --add-data "core\static;core\static" --add-data "core\migrations;core\migrations" ^
  --collect-submodules core --collect-submodules config --collect-submodules django.contrib ^
  --collect-data django.contrib.admin --hidden-import waitress --hidden-import whitenoise.middleware ^
  --hidden-import openpyxl --hidden-import cryptography launcher.py
if errorlevel 1 (echo BUILD FAILED & exit /b 1)
copy /Y CLIENT_GUIDE.txt dist\Chalk\ >nul
echo.
echo DONE. Zip the whole dist\Chalk folder and give it to the client.
