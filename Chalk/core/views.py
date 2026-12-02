from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from urllib.parse import quote
from django.conf import settings
from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from reportlab.lib.pagesizes import A5
from reportlab.pdfgen import canvas
from . import prefs
from .forms import *
from .models import *


def wa(phone, text):  # swap this one function for WhatsApp Cloud API later
    d = ''.join(c for c in phone if c.isdigit())
    if len(d) == 10: d = '91' + d
    return f'https://wa.me/{d}?text={quote(text)}'

def refresh():
    r = HttpResponse(); r['HX-Refresh'] = 'true'; return r

def fee_rows(insts):
    return [{'i': i, 'late': (date.today() - i.due_date).days, 'wa': wa(i.student.parent_whatsapp,
        f'Dear Parent, fee reminder for {i.student.name}: ₹{i.balance:.0f} is due on {i.due_date:%d %b %Y}. '
        f'Please pay via UPI: {prefs.upi()}. Thank you, {prefs.inst()}')} for i in insts]

def all_installments():
    return Installment.objects.select_related('student').prefetch_related('payments')

def att_pct(qs):
    n = qs.count()
    return round(100 * qs.filter(present=True).count() / n) if n else 0

def dashboard(request):
    if not prefs.configured(): return redirect('institute')   # first run: ask for institute name and UPI
    t = date.today()
    collected = Payment.objects.filter(paid_on__year=t.year, paid_on__month=t.month).aggregate(s=Sum('amount'))['s'] or Decimal(0)
    insts = list(all_installments())
    pending = sum((i.balance for i in insts), Decimal(0))
    overdue = [i for i in insts if i.status == 'overdue'][:10]
    total = collected + pending
    return render(request, 'core/dashboard.html', {
        'collected': collected, 'pending': pending, 'rows': fee_rows(overdue),
        'att': att_pct(Attendance.objects.filter(date=t)),
        'active': Student.objects.filter(active=True).count(),
        'prog': round(100 * collected / total) if total else 0})

def directory(request):
    q, b = request.GET.get('q', '').strip(), request.GET.get('batch', '')
    s = Student.objects.filter(active=True).prefetch_related('batches', 'installments__payments')
    if q: s = s.filter(Q(name__icontains=q) | Q(parent_whatsapp__icontains=q))
    if b: s = s.filter(batches__id=b)
    rows = []
    for x in s:
        ok = len(''.join(ch for ch in x.parent_whatsapp if ch.isdigit())) >= 10     # a real phone number
        rows.append({'s': x, 'tone': x.pk % 4, 'due': sum((i.balance for i in x.installments.all()), Decimal(0)),
                     'wa': wa(x.parent_whatsapp, f'Hello, this is {prefs.inst()} regarding {x.name}.') if ok else None})
    ctx = {'rows': rows, 'n': len(rows), 'b': b, 'q': q}
    if request.headers.get('HX-Request'):
        return render(request, 'core/_students.html', ctx)
    since, cards = date.today() - timedelta(days=6), []
    for x in Batch.objects.annotate(n=Count('students', filter=Q(students__active=True), distinct=True)):
        qs = Attendance.objects.filter(batch=x, date__gte=since); tot = qs.count()
        avg = round(100 * qs.filter(present=True).count() / tot) if tot else None
        cards.append({'b': x, 'n': x.n, 'avg': avg, 'cls': 'bad' if avg is None or avg < 70 else 'warn' if avg < 85 else 'ok'})
    ctx['cards'] = cards
    return render(request, 'core/directory.html', ctx)

FORMS = {'batch': BatchForm, 'student': StudentForm, 'installment': InstallmentForm, 'test': TestForm}

def drawer(request, kind, pk=None):
    Form = FORMS.get(kind)
    if not Form: raise Http404
    obj = get_object_or_404(Form._meta.model, pk=pk) if pk else None
    form = Form(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, 'Saved'); return refresh()
    return render(request, 'core/_drawer.html', {'form': form, 'title': f'{"Edit" if obj else "New"} {kind}', 'action': request.path})

def attendance(request):
    g = request.POST if request.method == 'POST' else request.GET
    d = parse_date(g.get('date', '')) or date.today()
    batch = Batch.objects.filter(pk=g.get('batch')).first() if g.get('batch') else None
    ctx = {'batches': Batch.objects.all(), 'batch': batch, 'd': d}
    if batch:
        students = batch.students.filter(active=True)
        if request.method == 'POST':
            absent = set(map(int, g.getlist('absent')))
            for s in students:
                Attendance.objects.update_or_create(student=s, batch=batch, date=d, defaults={'present': s.id not in absent})
            alerts = [(s, wa(s.parent_whatsapp, f'Dear Parent, {s.name} was absent from {batch.name} class on {d:%d %b %Y}. - {prefs.inst()}'))
                      for s in students if s.id in absent]
            return render(request, 'core/_att_saved.html', {'alerts': alerts, 'total': students.count()})
        done = {a.student_id: a.present for a in Attendance.objects.filter(batch=batch, date=d)}
        ctx['rows'] = [(s, not done.get(s.id, True)) for s in students]
    return render(request, 'core/attendance.html', ctx)

def fees(request):
    st = request.GET.get('status', '')
    insts = [i for i in all_installments() if not st or i.status == st]
    return render(request, 'core/fees.html', {'rows': fee_rows(insts), 'st': st})

def pay(request, pk):
    inst = get_object_or_404(all_installments(), pk=pk)
    form = PaymentForm(request.POST or None, inst=inst, initial={'amount': inst.balance, 'paid_on': date.today()})
    if form.is_valid():
        p = form.save(commit=False); p.installment = inst; p.save()
        messages.success(request, f'Payment saved · {p.receipt_no}'); return refresh()
    return render(request, 'core/_drawer.html', {'form': form, 'title': f'Record payment · {inst.student.name}', 'action': request.path})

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
        messages.success(request, 'Marks saved')
    got = {m.student_id: m.score for m in t.marks.all()}
    avg = round(sum(got.values()) / len(got), 1) if got else 0
    rows = []
    for s in studs:
        sc, link = got.get(s.id), None
        if sc is not None:
            ap = att_pct(Attendance.objects.filter(student=s, batch=t.batch))
            link = wa(s.parent_whatsapp, f'Report card · {t.title}\n{s.name} ({t.batch.name})\nMarks: {sc}/{t.max_marks} ({sc * 100 / t.max_marks:.1f}%)\nBatch average: {avg}/{t.max_marks}\nAttendance: {ap}%\n- {prefs.inst()}')
        rows.append({'s': s, 'score': sc, 'wa': link})
    return render(request, 'core/marks.html', {'t': t, 'rows': rows})


def institute(request):
    d = prefs.load()
    if request.method == 'POST':
        name, upi_id = request.POST.get('name', '').strip(), request.POST.get('upi', '').strip()
        if name and '@' in upi_id:
            prefs.save({'name': name, 'upi': upi_id}); messages.success(request, 'Institute details saved'); return redirect('dashboard')
        messages.error(request, 'Enter the institute name and a valid UPI ID (like name@bank).'); d = {'name': name, 'upi': upi_id}
    return render(request, 'core/institute.html', {'d': d, 'first': not prefs.configured()})
