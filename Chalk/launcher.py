import os, socket, sys, threading, time, traceback, webbrowser
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.desktop_settings')
PORT = 8765
URL = f'http://127.0.0.1:{PORT}/'

def running():
    s = socket.socket(); r = s.connect_ex(('127.0.0.1', PORT)) == 0; s.close(); return r

def main():
    if running(): webbrowser.open(URL); return          # already open: just show it
    import django; django.setup()
    from django.conf import settings
    log = open(os.path.join(settings.DATA_DIR, 'chalk.log'), 'a', buffering=1)
    if sys.stdout is None: sys.stdout = log             # windowed exe has no console
    if sys.stderr is None: sys.stderr = log
    try:
        from django.core.management import call_command
        call_command('migrate', interactive=False, verbosity=0)
        from core.backup import auto_backup
        def loop():
            while True:
                try: auto_backup()
                except Exception: traceback.print_exc()
                time.sleep(4 * 3600)
        threading.Thread(target=loop, daemon=True).start()
        threading.Timer(1.2, lambda: webbrowser.open(URL)).start()
        from django.core.wsgi import get_wsgi_application
        from waitress import serve
        serve(get_wsgi_application(), host='127.0.0.1', port=PORT, threads=4)   # local machine only
    except Exception:
        traceback.print_exc(file=log)

if __name__ == '__main__': main()
