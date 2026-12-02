@echo off
REM STEP 1 of 2 (run once on your Windows PC). Then run build.bat.
cd /d "%~dp0"
if not exist venv (py -3.12 -m venv venv 2>nul || python -m venv venv)
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt || goto fail
python manage.py makemigrations core --noinput || goto fail
echo.
echo SETUP COMPLETE. Run build.bat next.
exit /b 0
:fail
echo.
echo SETUP FAILED - read the message above.
exit /b 1