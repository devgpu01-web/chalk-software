"""Three roles: owner (everything), accounts (fees, students, notices), teacher (attendance, marks, notices)."""
ALL = {'owner', 'accounts', 'teacher'}
OA = {'owner', 'accounts'}
RULES = {  # url name -> roles allowed. Anything not listed is owner-only (data, users, institute, backup, quit).
    'dashboard': ALL, 'attendance': ALL, 'directory': ALL, 'student': ALL, 'notices': ALL,
    'login': ALL, 'logout': ALL, 'activate': ALL, 'setup': ALL,
    'fees': OA, 'pay': OA, 'receipt': OA, 'fee_plan': OA,
    'marks': {'owner', 'teacher'}, 'marks_entry': {'owner', 'teacher'},
}
DRAWER_KINDS = {'accounts': {'student', 'installment'}, 'teacher': {'test'}}
DELETE_KINDS = {'accounts': {'installment', 'payment'}, 'teacher': {'test'}}
HOME = {'owner': 'dashboard', 'accounts': 'dashboard', 'teacher': 'attendance'}

def role_of(user):
    if not user or not user.is_authenticated: return ''
    if user.is_superuser: return 'owner'
    names = set(user.groups.values_list('name', flat=True))
    for group, role in (('Owner', 'owner'), ('Accounts', 'accounts'), ('Teacher', 'teacher')):
        if group in names: return role
    return 'teacher'          # least access when no role is set

def can(role, name, kwargs):
    if role == 'owner': return True
    if name in ('drawer', 'drawer_edit'): return kwargs.get('kind') in DRAWER_KINDS.get(role, ())
    if name == 'delete': return kwargs.get('kind') in DELETE_KINDS.get(role, ())
    return role in RULES.get(name, ())
