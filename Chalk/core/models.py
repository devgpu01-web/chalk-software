from decimal import Decimal
from datetime import date
from django.db import models

MONEY = dict(max_digits=9, decimal_places=2)

class Batch(models.Model):
    name = models.CharField(max_length=80)
    subject = models.CharField(max_length=80)
    timing = models.CharField(max_length=80, blank=True)
    default_fee = models.DecimalField(default=0, **MONEY)
    active = models.BooleanField(default=True)
    def __str__(self): return self.name

class Student(models.Model):
    name = models.CharField(max_length=120)
    batches = models.ManyToManyField(Batch, related_name='students', blank=True)
    phone = models.CharField('Student phone', max_length=15, blank=True)
    parent_whatsapp = models.CharField('Parent WhatsApp (+91)', max_length=15)
    active = models.BooleanField(default=True)
    joined_on = models.DateField(default=date.today)
    class Meta:
        ordering = ['name']
        indexes = [models.Index(fields=['name'])]
    def __str__(self): return self.name

class Installment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='installments')
    title = models.CharField(max_length=80, default='Installment')
    amount = models.DecimalField(**MONEY)
    due_date = models.DateField()
    class Meta:
        ordering = ['due_date']
        indexes = [models.Index(fields=['due_date'])]
    @property
    def paid(self): return sum((p.amount for p in self.payments.all()), Decimal('0'))
    @property
    def balance(self): return self.amount - self.paid
    @property
    def status(self):
        if self.balance <= 0: return 'paid'
        if self.due_date < date.today(): return 'overdue'
        return 'partial' if self.paid > 0 else 'pending'

class Payment(models.Model):
    MODES = [('cash', 'Cash'), ('upi', 'UPI'), ('cheque', 'Cheque')]
    installment = models.ForeignKey(Installment, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(**MONEY)
    mode = models.CharField(max_length=10, choices=MODES, default='upi')
    paid_on = models.DateField(default=date.today)
    receipt_no = models.CharField(max_length=20, unique=True, null=True, blank=True)
    class Meta: indexes = [models.Index(fields=['paid_on'])]
    def save(self, *a, **k):
        super().save(*a, **k)
        if not self.receipt_no:
            self.receipt_no = f'RC-{self.pk:05d}'
            super().save(update_fields=['receipt_no'])

class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    date = models.DateField()
    present = models.BooleanField(default=True)
    class Meta:
        unique_together = ('student', 'batch', 'date')
        indexes = [models.Index(fields=['date'])]

class Test(models.Model):
    title = models.CharField(max_length=100)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='tests')
    subject = models.CharField(max_length=80)
    max_marks = models.PositiveIntegerField(default=100)
    date = models.DateField(default=date.today)
    class Meta: ordering = ['-date']

class Mark(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='marks')
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    score = models.DecimalField(max_digits=5, decimal_places=1)
    class Meta: unique_together = ('test', 'student')
