from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from urllib.parse import quote
from django.contrib import messages
from django.contrib.auth.models import Group, User
from django.db.models import Count, Q, Sum
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST
from reportlab.lib.pagesizes import A5
from reportlab.pdfgen import canvas
from . import prefs, roles
from .forms import BatchForm, FeePlanForm, InstallmentForm, PaymentForm, StudentForm, TestForm
from .models import Attendance, Batch, Installment, Mark, Payment, Student, Test


# ---------- helpers ----------
def digits(p): return ''.join(c for c in (p or '') if c.isdigit())
def valid_phone(p): return len(digits(p).lstrip('0')) >= 10

def wa(phone, text):  # swap this one function for WhatsApp Cloud API later
    d = digits(phone).lstrip('0')
    if len(d) == 10: d = '91' + d
    return f'https://wa.me/{d}?text={quote(text)}'

def refresh():
    r = HttpResponse(); r['HX-Refresh'] = 'true'; return r

def all_installments():
    return Installment.objects.select_related('student').prefetch_related('payments')

def fee_rows(insts):
    rows = []
    for i in insts:
        s, ph = i.student, i.student.parent_whatsapp
        rc = [{'p': p, 'wa': wa(ph, f'Dear Parent, we received ₹{p.amount:.0f} on {p.paid_on:%d %b %Y} for {s.name} ({i.title}). '
                                    f'Receipt {p.receipt_no}. Balance: ₹{i.balance:.0f}. Thank you, {prefs.inst()}')} for p in i.payments.all()]
        rows.append({'i': i, 'rc': rc, 'ok': valid_phone(ph), 'late': (date.today() - i.due_date).days,
                     'wa': wa(ph, f'Dear Parent, fee reminder for {s.name}: ₹{i.balance:.0f} is due on {i.due_date:%d %b %Y}. '
                                  f'Please pay via UPI: {prefs.upi()}. Thank you, {prefs.inst()}')})
    return rows

def att_pct(qs):
    n = qs.count()
    return round(100 * qs.filter(present=True).count() / n) if n else 0

def pct_badge(p): return 'ok' if p >= 75 else 'warn' if p >= 40 else 'bad'


# ---------- dashboard ----------
def dashboard(request):
    role = roles.role_of(request.user)
    if role == 'teacher': return redirect('attendance')
    if role == 'owner' and not prefs.configured(): return redirect('institute')   # first run: institute name and UPI
    t = date.today()
    collected = Payment.objects.filter(paid_on__year=t.year, paid_on__month=t.month).aggregate(s=Sum('amount'))['s'] or Decimal(0)
    insts = list(all_installments())
    pending = sum((i.balance for i in insts), Decimal(0))
    overdue = [i for i in insts if i.status == 'overdue']
    soon = [i for i in insts if i.balance > 0 and t <= i.due_date <= t + timedelta(days=7)]
    total = collected + pending
    return render(request, 'core/dashboard.html', {
        'collected': collected, 'pending': pending, 'rows': fee_rows(overdue[:10]), 'overdue_n': len(overdue),
        'soon': fee_rows(soon[:8]), 'att': att_pct(Attendance.objects.filter(date=t)),
        'active': Student.objects.filter(active=True).count(), 'prog': round(100 * collected / total) if total else 0})


# ---------- batches and students ----------
def directory(request):
    q, b = request.GET.get('q', '').strip(), request.GET.get('batch', '')
    arch = request.GET.get('show') == 'archived'
    s = Student.objects.filter(active=not arch).prefetch_related('batches', 'installments__payments')
    if q: s = s.filter(Q(name__icontains=q) | Q(parent_whatsapp__icontains=q))
    if b: s = s.filter(batches__id=b)
    rows = [{'s': x, 'tone': x.pk % 4, 'due': sum((i.balance for i in x.installments.all()), Decimal(0)),
             'wa': wa(x.parent_whatsapp, f'Hello, this is {prefs.inst()} regarding {x.name}.') if valid_phone(x.parent_whatsapp) else None} for x in s]
    ctx = {'rows': rows, 'n': len(rows), 'b': b, 'q': q, 'arch': arch}
    if request.headers.get('HX-Request'): return render(request, 'core/_students.html', ctx)
    since, cards = date.today() - timedelta(days=6), []
    for x in Batch.objects.filter(active=not arch).annotate(n=Count('students', filter=Q(students__active=True), distinct=True)):
        qs = Attendance.objects.filter(batch=x, date__gte=since); tot = qs.count()
        avg = round(100 * qs.filter(present=True).count() / tot) if tot else None
        cards.append({'b': x, 'n': x.n, 'avg': avg, 'cls': 'bad' if avg is None or avg < 70 else 'warn' if avg < 85 else 'ok'})
    ctx['cards'] = cards
    return render(request, 'core/directory.html', ctx)

def student(request, pk):
    s = get_object_or_404(Student.objects.prefetch_related('batches'), pk=pk)
    show_fees = roles.role_of(request.user) in ('owner', 'accounts')
    t = date.today(); allatt = Attendance.objects.filter(student=s); recent = allatt.filter(date__gte=t - timedelta(days=29))
    pct = lambda qs: round(100 * qs.filter(present=True).count() / qs.count()) if qs.count() else None
    mk = []
    for m in Mark.objects.filter(student=s).select_related('test__batch').order_by('-test__date')[:12]:
        p = round(m.score * 100 / m.test.max_marks, 1); mk.append({'m': m, 'pct': p, 'cls': pct_badge(p)})
    ctx = {'s': s, 'att30': pct(recent), 'att_all': pct(allatt), 'marks': mk, 'show_fees': show_fees, 'ok': valid_phone(s.parent_whatsapp),
           'absent': list(recent.filter(present=False).select_related('batch').order_by('-date')[:10]),
           'wa': wa(s.parent_whatsapp, f'Hello, this is {prefs.inst()} regarding {s.name}.')}
    if show_fees:
        insts = list(all_installments().filter(student=s))
        ctx.update(rows=fee_rows(insts), due=sum((i.balance for i in insts), Decimal(0)))
    return render(request, 'core/student.html', ctx)


# ---------- forms in the slide-over drawer ----------
FORMS = {'batch': BatchForm, 'student': StudentForm, 'installment': InstallmentForm, 'test': TestForm}

def drawer(request, kind, pk=None):
    Form = FORMS.get(kind)
    if not Form: raise Http404
    obj = get_object_or_404(Form._meta.model, pk=pk) if pk else None
    form = Form(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, 'Saved'); return refresh()
    ctx = {'form': form, 'title': f'{"Edit" if obj else "New"} {kind}', 'action': request.path}
    if obj and kind in ('installment', 'test'): ctx['delete_url'] = reverse('delete', args=[kind, obj.pk])
    return render(request, 'core/_drawer.html', ctx)

@require_POST
def delete(request, kind, pk):
    model = {'installment': Installment, 'test': Test, 'payment': Payment}.get(kind)
    if not model: raise Http404
    get_object_or_404(model, pk=pk).delete(); messages.success(request, 'Deleted'); return refresh()


# ---------- attendance ----------
def attendance(request):
    g = request.POST if request.method == 'POST' else request.GET
    d = parse_date(g.get('date', '')) or date.today()
    batch = Batch.objects.filter(pk=g.get('batch'), active=True).first() if g.get('batch') else None
    ctx = {'batches': Batch.objects.filter(active=True), 'batch': batch, 'd': d}
    if batch:
        students = batch.students.filter(active=True)
        if request.method == 'POST':
            absent = set(map(int, g.getlist('absent')))
            for s in students:
                Attendance.objects.update_or_create(student=s, batch=batch, date=d, defaults={'present': s.id not in absent})
            alerts = [(s, wa(s.parent_whatsapp, f'Dear Parent, {s.name} was absent from {batch.name} class on {d:%d %b %Y}. - {prefs.inst()}'))
                      for s in students if s.id in absent and valid_phone(s.parent_whatsapp)]
            return render(request, 'core/_att_saved.html', {'alerts': alerts, 'total': students.count(), 'absent_n': len(absent)})
        done = {a.student_id: a.present for a in Attendance.objects.filter(batch=batch, date=d)}
        ctx['rows'] = [(s, not done.get(s.id, True)) for s in students]
    return render(request, 'core/attendance.html', ctx)


# ---------- fees ----------
def fees(request):
    st = request.GET.get('status', '')
    insts = [i for i in all_installments() if not st or i.status == st]
    return render(request, 'core/fees.html', {'rows': fee_rows(insts), 'st': st})

def fee_plan(request):
    form = FeePlanForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        made, n = form.create(); messages.success(request, f'{made} installment(s) created for {n} student(s)'); return refresh()
    return render(request, 'core/_drawer.html', {'form': form, 'title': 'Create fee plan', 'action': request.path})

def pay(request, pk):
    inst = get_object_or_404(all_installments(), pk=pk)
    form = PaymentForm(request.POST or None, inst=inst, initial={'amount': inst.balance, 'paid_on': date.today()})
    if form.is_valid():
        p = form.save(commit=False); p.installment = inst; p.save()
        messages.success(request, f'Payment saved · {p.receipt_no}'); return refresh()
    pays = [{'p': p, 'del': reverse('delete', args=['payment', p.pk])} for p in inst.payments.all()]
    return render(request, 'core/_drawer.html', {'form': form, 'title': f'Record payment · {inst.student.name}', 'action': request.path, 'payments': pays})

def receipt(request, pk):
    p = get_object_or_404(Payment.objects.select_related('installment__student'), pk=pk)
    i, s = p.installment, p.installment.student
    buf = BytesIO(); c = canvas.Canvas(buf, pagesize=A5); w, h = A5
    c.setFont('Helvetica-Bold', 18); c.drawString(40, h - 60, prefs.inst())
    c.setFont('Helvetica', 10); c.setFillGray(.4); c.drawString(40, h - 78, 'Fee Receipt'); c.setFillGray(0)
    y = h - 120
    for k, v in [('Receipt no', p.receipt_no), ('Date', f'{p.paid_on:%d %b %Y}'), ('Student', s.name),
                 ('For', i.title), ('Mode', p.get_mode_display()), ('Paid', f'Rs. {p.amount:.2f}'),
                 ('Installment total', f'Rs. {i.amount:.2f}'), ('Balance remaining', f'Rs. {i.balance:.2f}')]:
        c.setFont('Helvetica', 10); c.drawString(40, y, k); c.setFont('Helvetica-Bold', 11); c.drawString(170, y, v); y -= 24
    c.setFont('Helvetica', 8); c.setFillGray(.5); c.drawString(40, 40, 'Computer-generated receipt.')
    c.save(); buf.seek(0)
    return FileResponse(buf, filename=f'{p.receipt_no}.pdf', content_type='application/pdf')


# ---------- tests and marks ----------
def tests(request):
    return render(request, 'core/tests.html', {'tests': Test.objects.select_related('batch')})

def marks_entry(request, pk):
    t = get_object_or_404(Test.objects.select_related('batch'), pk=pk)
    studs = list(t.batch.students.filter(active=True))
    if request.method == 'POST':
        for s in studs:
            v = request.POST.get(f'm{s.id}', '').strip()
            if not v: Mark.objects.filter(test=t, student=s).delete(); continue
            try: sc = Decimal(v)
            except Exception: continue
            if 0 <= sc <= t.max_marks: Mark.objects.update_or_create(test=t, student=s, defaults={'score': sc})
        messages.success(request, 'Marks saved'); return redirect('marks_entry', pk=pk)
    got = {m.student_id: m.score for m in t.marks.all()}
    avg = round(sum(got.values()) / len(got), 1) if got else 0
    rows = []
    for s in studs:
        sc, link = got.get(s.id), None
        if sc is not None and valid_phone(s.parent_whatsapp):
            ap = att_pct(Attendance.objects.filter(student=s, batch=t.batch))
            link = wa(s.parent_whatsapp, f'Report card · {t.title}\n{s.name} ({t.batch.name})\nMarks: {sc}/{t.max_marks} ({sc * 100 / t.max_marks:.1f}%)\nBatch average: {avg}/{t.max_marks}\nAttendance: {ap}%\n- {prefs.inst()}')
        rows.append({'s': s, 'score': sc, 'wa': link})
    return render(request, 'core/marks.html', {'t': t, 'rows': rows})


# ---------- notices (message every parent of a batch) ----------
def notices(request):
    b, msg = request.GET.get('batch', ''), request.GET.get('msg', '').strip()
    studs = Student.objects.filter(active=True)
    if b: studs = studs.filter(batches__id=b)
    rows, skipped = [], 0
    if msg:
        for s in studs.distinct():
            if valid_phone(s.parent_whatsapp): rows.append({'s': s, 'wa': wa(s.parent_whatsapp, f'Dear Parent of {s.name},\n{msg}\n- {prefs.inst()}')})
            else: skipped += 1
    return render(request, 'core/notices.html', {'batches': Batch.objects.filter(active=True), 'b': b, 'msg': msg, 'rows': rows, 'skipped': skipped})


# ---------- institute details and staff users (owner only) ----------
def institute(request):
    d = prefs.load()
    if request.method == 'POST':
        name, upi_id = request.POST.get('name', '').strip(), request.POST.get('upi', '').strip()
        if name and '@' in upi_id:
            prefs.save({'name': name, 'upi': upi_id}); messages.success(request, 'Institute details saved'); return redirect('dashboard')
        messages.error(request, 'Enter the institute name and a valid UPI ID (like name@bank).'); d = {'name': name, 'upi': upi_id}
    return render(request, 'core/institute.html', {'d': d, 'first': not prefs.configured()})

GROUPS = {'owner': 'Owner', 'accounts': 'Accounts', 'teacher': 'Teacher'}

def users(request):
    if request.method == 'POST':
        act, p = request.POST.get('action'), request.POST
        if act == 'create':
            name, pw, role = p.get('username', '').strip(), p.get('password', ''), p.get('role')
            if not name or role not in GROUPS: messages.error(request, 'Enter a username and choose a role.')
            elif User.objects.filter(username=name).exists(): messages.error(request, 'That username is already taken.')
            elif len(pw) < 8: messages.error(request, 'The password must be at least 8 characters.')
            else:
                u = User.objects.create_user(username=name, password=pw, first_name=p.get('full', '').strip())
                if role == 'owner': u.is_staff = u.is_superuser = True; u.save()
                u.groups.add(Group.objects.get_or_create(name=GROUPS[role])[0]); messages.success(request, f'Login created for {name}')
        elif act in ('toggle', 'reset'):
            u = get_object_or_404(User, pk=p.get('id'))
            if act == 'reset':
                if len(p.get('password', '')) < 8: messages.error(request, 'The password must be at least 8 characters.')
                else: u.set_password(p['password']); u.save(); messages.success(request, f'Password changed for {u.username}')
            elif u == request.user: messages.error(request, 'You cannot deactivate your own login.')
            elif u.is_active and u.is_superuser and not User.objects.filter(is_active=True, is_superuser=True).exclude(pk=u.pk).exists():
                messages.error(request, 'There must be at least one active owner.')
            else: u.is_active = not u.is_active; u.save(); messages.success(request, f'{u.username} is now {"active" if u.is_active else "disabled"}')
        return redirect('users')
    return render(request, 'core/users.html', {'rows': [{'u': u, 'role': roles.role_of(u)} for u in User.objects.order_by('username')]})
