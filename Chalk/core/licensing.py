import base64, hashlib, os, sys, uuid
from pathlib import Path
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.urls import reverse

PUBLIC_KEY = '8N6z9yqbtN1TyrZof9C/IyoKK1L7W8HlpgnWcwpuo84='   # output of tools/make_keys.py (safe to ship; private.key never ships)

def machine_id():
    raw = ''
    try:
        if sys.platform == 'win32':
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography', 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
            raw = winreg.QueryValueEx(k, 'MachineGuid')[0]
        elif os.path.exists('/etc/machine-id'):
            raw = open('/etc/machine-id').read().strip()
    except Exception: pass
    h = hashlib.sha256(('chalk|' + (raw or str(uuid.getnode()))).encode()).hexdigest()[:16].upper()
    return '-'.join(h[i:i + 4] for i in range(0, 16, 4))

def _verify(key, mid):
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        t = key.replace('-', '').replace(' ', '').strip().upper()
        sig = base64.b32decode(t + '=' * (-len(t) % 8))
        Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY)).verify(sig, mid.encode())
        return True
    except Exception:
        return False

def _file(): return Path(settings.DATA_DIR) / 'license.key'

def is_licensed():
    try: return _verify(_file().read_text(), machine_id())
    except Exception: return False

_has_user = False
class LicenseMiddleware:
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        global _has_user
        p = request.path
        if not p.startswith('/static/'):
            if not is_licensed():
                if p != reverse('activate'): return redirect('activate')
            elif not _has_user:
                _has_user = User.objects.exists()
                if not _has_user and p != reverse('setup'): return redirect('setup')
        return self.get_response(request)

def activate(request):
    if is_licensed(): return redirect('login')
    err = ''
    if request.method == 'POST':
        k = request.POST.get('key', '')
        if _verify(k, machine_id()):
            _file().write_text(k.strip()); return redirect('setup')
        err = 'That key is not valid for this computer.'
    return render(request, 'core/gate.html', {'mid': machine_id(), 'err': err})

def setup(request):
    if User.objects.exists(): return redirect('login')
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        u = form.save(commit=False); u.is_staff = u.is_superuser = True; u.save()
        return redirect('login')
    return render(request, 'core/gate.html', {'form': form})
