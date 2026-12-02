# Chalk - build the Windows exe

On your Windows PC (Python 3.12 installed, "Add to PATH" ticked), inside this folder:

1. `setup_windows.bat`   installs everything, creates your key pair and puts the public key in the app, creates migrations.
2. Back up `private.key` in two places. Never give it to a client. Never run make_keys again.
3. `build.bat`           creates `dist\Chalk\Chalk.exe` (and adds CLIENT_GUIDE.txt).
4. Test: delete `%LOCALAPPDATA%\Chalk`, open `dist\Chalk\Chalk.exe`, activate with a key you make for your own Machine ID.
5. Give the client the whole `dist\Chalk` folder. They send you their Machine ID.
6. `venv\Scripts\activate` then `python tools\make_license.py THEIR-MACHINE-ID` and send the key.

Developer mode (browser, not exe): `venv\Scripts\activate`, `python manage.py migrate`, `python manage.py createsuperuser`, `python manage.py runserver`.
No demo data is included. The app starts empty.
