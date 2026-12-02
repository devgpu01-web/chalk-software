import os, secrets
from pathlib import Path
from .settings import *

def _data_dir():
    base = os.environ.get('CHALK_DATA_DIR') or os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'Chalk')
    Path(base).mkdir(parents=True, exist_ok=True)
    return base

DATA_DIR = _data_dir()                       # database, backups, license, logs all live here
DEBUG = False
ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': os.path.join(DATA_DIR, 'chalk.sqlite3')}}
_k = Path(DATA_DIR) / 'secret.key'
if not _k.exists(): _k.write_text(secrets.token_urlsafe(50))
SECRET_KEY = _k.read_text()
MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
MIDDLEWARE.insert(2, 'core.licensing.LicenseMiddleware')
WHITENOISE_USE_FINDERS = True
STATIC_URL = '/static/'
SESSION_COOKIE_AGE = 60 * 60 * 12
