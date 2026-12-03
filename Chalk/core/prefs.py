import json
from pathlib import Path
from django.conf import settings

def _file(): return Path(getattr(settings, 'DATA_DIR', settings.BASE_DIR)) / 'institute.json'

def load():
    try: return json.loads(_file().read_text(encoding='utf-8'))
    except Exception: return {}

def save(d): _file().write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
def inst(): return load().get('name') or 'Your Institute'
def upi(): return load().get('upi') or 'your-upi-id'
def configured(): d = load(); return bool(d.get('name') and d.get('upi'))
def context(request):   # template context processor: institute name + who is signed in
    from . import roles
    role = roles.role_of(getattr(request, 'user', None))
    return {'institute_name': load().get('name', ''), 'role': role, 'is_owner': role == 'owner',
            'can_fees': role in ('owner', 'accounts'), 'can_marks': role in ('owner', 'teacher')}
