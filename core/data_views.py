import os, threading
from datetime import date
from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect, render
from . import backup as bk

def data(request):
    files = sorted(bk.bk_dir().glob('chalk-*.db'), reverse=True)
    xl = sorted((bk.bk_dir() / 'excel').glob('*.xlsx'), reverse=True)
    return render(request, 'core/data.html', {'month': f'{date.today():%Y-%m}', 'dbs': files[:10], 'xls': xl, 'path': settings.DATA_DIR})

def export(request):
    m = request.GET.get('month') or f'{date.today():%Y-%m}'
    return FileResponse(bk.export_workbook(m), as_attachment=True, filename=f'chalk-{m}.xlsx')

def upload(request):
    if request.method == 'POST' and request.FILES.get('file'):
        try:
            n = bk.import_workbook(request.FILES['file'])
            messages.success(request, 'Imported: ' + ', '.join(f'{v} {k}' for k, v in n.items()) if n else 'Nothing found to import')
        except Exception:
            messages.error(request, 'Could not read that file. Use an Excel file downloaded from Chalk.')
    return redirect('data')

def backup_now(request):
    if request.method == 'POST': bk.backup_db(); messages.success(request, 'Backup created')
    return redirect('data')

def get_file(request, kind, name):
    p = bk.bk_dir() / ('excel' if kind == 'xlsx' else '') / os.path.basename(name)
    if not p.is_file(): raise Http404
    return FileResponse(open(p, 'rb'), as_attachment=True, filename=p.name)

def quit_app(request):
    if request.method != 'POST': return redirect('dashboard')
    threading.Timer(0.6, lambda: os._exit(0)).start()
    return HttpResponse('<body style="font-family:system-ui;text-align:center;padding:20vh 20px"><h2>Chalk has closed.</h2><p>You can close this tab. Double-click Chalk to open it again.</p></body>')
