import sqlite3
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from django.conf import settings
from django.db import transaction
from openpyxl import Workbook, load_workbook
from .models import *

def bk_dir():
    p = Path(settings.DATA_DIR) / 'backups'; (p / 'excel').mkdir(parents=True, exist_ok=True); return p

def backup_db():
    dst = bk_dir() / f'chalk-{datetime.now():%Y-%m-%d_%H%M%S}.db'
    src, out = sqlite3.connect(settings.DATABASES['default']['NAME']), sqlite3.connect(dst)
    src.backup(out); out.close(); src.close()
    for old in sorted(bk_dir().glob('chalk-*.db'))[:-30]: old.unlink()   # keep newest 30
    return dst

def auto_backup():
    """Runs at launch and every few hours: one DB backup per day + this month's Excel file refreshed."""
    d = bk_dir()
    if not list(d.glob(f'chalk-{date.today():%Y-%m-%d}_*.db')): backup_db()
    m = f'{date.today():%Y-%m}'
    export_workbook(m, to=d / 'excel' / f'chalk-{m}.xlsx')

def export_workbook(month, to=None):
    y, m = map(int, month.split('-'))
    wb = Workbook(); wb.remove(wb.active)
    def sheet(name, head, rows):
        ws = wb.create_sheet(name); ws.append(head)
        for r in rows: ws.append(r)
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith('='): cell.data_type = 's'
        ws.freeze_panes = 'A2'
        for i, h in enumerate(head, 1): ws.column_dimensions[ws.cell(1, i).column_letter].width = max(14, len(h) + 4)
    sheet('Batches', ['name', 'subject', 'timing', 'default_fee', 'active'],
          [[b.name, b.subject, b.timing, float(b.default_fee), 'Yes' if b.active else 'No'] for b in Batch.objects.all()])
    sheet('Students', ['name', 'batches', 'phone', 'parent_whatsapp', 'active', 'joined_on'],
          [[s.name, ', '.join(b.name for b in s.batches.all()), s.phone, s.parent_whatsapp, 'Yes' if s.active else 'No', s.joined_on] for s in Student.objects.prefetch_related('batches')])
    insts = Installment.objects.select_related('student').prefetch_related('payments')
    sheet('Installments', ['student', 'parent_whatsapp', 'title', 'amount', 'due_date', 'paid', 'balance'],
          [[i.student.name, i.student.parent_whatsapp, i.title, float(i.amount), i.due_date, float(i.paid), float(i.balance)] for i in insts])
    pays = Payment.objects.filter(paid_on__year=y, paid_on__month=m).select_related('installment__student')
    sheet('Payments', ['receipt_no', 'student', 'parent_whatsapp', 'installment', 'due_date', 'amount', 'mode', 'paid_on'],
          [[p.receipt_no, p.installment.student.name, p.installment.student.parent_whatsapp, p.installment.title, p.installment.due_date, float(p.amount), p.mode, p.paid_on] for p in pays])
    att = Attendance.objects.filter(date__year=y, date__month=m).select_related('student', 'batch')
    sheet('Attendance', ['student', 'parent_whatsapp', 'batch', 'date', 'present'],
          [[a.student.name, a.student.parent_whatsapp, a.batch.name, a.date, 'Yes' if a.present else 'No'] for a in att])
    tests = Test.objects.filter(date__year=y, date__month=m).select_related('batch')
    sheet('Tests', ['title', 'batch', 'subject', 'max_marks', 'date'], [[t.title, t.batch.name, t.subject, t.max_marks, t.date] for t in tests])
    mk = Mark.objects.filter(test__in=tests).select_related('test__batch', 'student')
    sheet('Marks', ['test_title', 'test_date', 'batch', 'student', 'parent_whatsapp', 'score'],
          [[k.test.title, k.test.date, k.test.batch.name, k.student.name, k.student.parent_whatsapp, float(k.score)] for k in mk])
    if to: wb.save(to); return to
    buf = BytesIO(); wb.save(buf); buf.seek(0); return buf

def _d(v):
    if isinstance(v, datetime): return v.date()
    return v if isinstance(v, date) else date.fromisoformat(str(v)[:10])

def import_workbook(f):
    """Merges a Chalk Excel file into the database. Existing records are updated, never duplicated."""
    wb, n = load_workbook(f, data_only=True), {}
    def rows(name):
        if name not in wb.sheetnames: return []
        it = wb[name].iter_rows(values_only=True); head = [str(c).strip() if c else '' for c in next(it, [])]
        return [dict(zip(head, r)) for r in it if any(c is not None for c in r)]
    def bump(k): n[k] = n.get(k, 0) + 1
    stu = lambda r: Student.objects.filter(name=r['student'], parent_whatsapp=str(r['parent_whatsapp'])).first()
    with transaction.atomic():
        for r in rows('Batches'):
            Batch.objects.update_or_create(name=r['name'], defaults=dict(subject=r['subject'] or '', timing=r['timing'] or '', default_fee=r['default_fee'] or 0, active=str(r.get('active') or 'Yes').lower() in ('yes', 'true', '1'))); bump('Batches')
        for r in rows('Students'):
            s, _ = Student.objects.update_or_create(name=r['name'], parent_whatsapp=str(r['parent_whatsapp']),
                defaults=dict(phone=str(r['phone'] or ''), active=str(r['active']).lower() in ('yes', 'true', '1')))
            if r.get('joined_on'): s.joined_on = _d(r['joined_on']); s.save()
            s.batches.set(Batch.objects.filter(name__in=[x.strip() for x in str(r['batches'] or '').split(',') if x.strip()])); bump('Students')
        for r in rows('Installments'):
            if stu(r): Installment.objects.update_or_create(student=stu(r), title=r['title'], due_date=_d(r['due_date']), defaults=dict(amount=r['amount'])); bump('Installments')
        for r in rows('Payments'):
            s = stu(r); i = s and Installment.objects.filter(student=s, title=r['installment'], due_date=_d(r['due_date'])).first()
            if i: Payment.objects.update_or_create(receipt_no=r['receipt_no'], defaults=dict(installment=i, amount=r['amount'], mode=r['mode'], paid_on=_d(r['paid_on']))); bump('Payments')
        for r in rows('Attendance'):
            s, b = stu(r), Batch.objects.filter(name=r['batch']).first()
            if s and b: Attendance.objects.update_or_create(student=s, batch=b, date=_d(r['date']), defaults=dict(present=str(r['present']).lower() == 'yes')); bump('Attendance')
        for r in rows('Tests'):
            b = Batch.objects.filter(name=r['batch']).first()
            if b: Test.objects.update_or_create(title=r['title'], batch=b, date=_d(r['date']), defaults=dict(subject=r['subject'] or '', max_marks=r['max_marks'])); bump('Tests')
        for r in rows('Marks'):
            s, t = stu(r), Test.objects.filter(title=r['test_title'], date=_d(r['test_date']), batch__name=r['batch']).first()
            if s and t: Mark.objects.update_or_create(test=t, student=s, defaults=dict(score=r['score'])); bump('Marks')
    return n
