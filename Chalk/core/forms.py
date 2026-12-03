from datetime import date
from django import forms
from django.db.models import Q
from .models import Batch, Student, Installment, Payment, Test
from .planning import add_months

D = lambda: forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')

def style(form):
    for f in form.fields.values():
        if not isinstance(f.widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)): f.widget.attrs['class'] = 'field'

class Styled(forms.ModelForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); style(self)

class BatchForm(Styled):
    class Meta:
        model = Batch; fields = ['name', 'subject', 'timing', 'default_fee', 'active']
        labels = {'default_fee': 'Monthly fee (Rs.)', 'active': 'Active batch (untick to archive)'}

class StudentForm(Styled):
    class Meta:
        model = Student; fields = ['name', 'batches', 'phone', 'parent_whatsapp', 'joined_on', 'active']
        widgets = {'batches': forms.CheckboxSelectMultiple, 'joined_on': D()}
        labels = {'active': 'Active student (untick when the student leaves)', 'joined_on': 'Joined on'}
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        q = Q(active=True)
        if self.instance.pk: q |= Q(students=self.instance)
        self.fields['batches'].queryset = Batch.objects.filter(q).distinct()
        self.fields['parent_whatsapp'].help_text = '10-digit mobile number. Used for every WhatsApp message.'
    def clean_parent_whatsapp(self):
        d = ''.join(c for c in self.cleaned_data['parent_whatsapp'] if c.isdigit()).lstrip('0')
        if len(d) < 10: raise forms.ValidationError('Enter a valid 10-digit mobile number.')
        return d[-10:]

class InstallmentForm(Styled):
    class Meta:
        model = Installment; fields = ['student', 'title', 'amount', 'due_date']; widgets = {'due_date': D()}
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields['student'].queryset = Student.objects.filter(Q(active=True) | Q(installments=self.instance)).distinct() if self.instance.pk else Student.objects.filter(active=True)

class TestForm(Styled):
    class Meta:
        model = Test; fields = ['title', 'batch', 'subject', 'max_marks', 'date']; widgets = {'date': D()}
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.fields['batch'].queryset = Batch.objects.filter(active=True)

class PaymentForm(Styled):
    class Meta:
        model = Payment; fields = ['amount', 'mode', 'paid_on']; widgets = {'paid_on': D()}
    def __init__(self, *a, inst=None, **k):
        super().__init__(*a, **k); self.inst = inst
    def clean_amount(self):
        a = self.cleaned_data['amount']
        if a <= 0 or a > self.inst.balance: raise forms.ValidationError(f'Enter an amount up to {self.inst.balance}')
        return a

class FeePlanForm(forms.Form):
    """Creates many installments at once, for a whole batch or one student."""
    batch = forms.ModelChoiceField(Batch.objects.filter(active=True), required=False, empty_label='-- choose a batch --', label='Whole batch')
    student = forms.ModelChoiceField(Student.objects.filter(active=True), required=False, empty_label='-- or one student --', label='Or a single student')
    title = forms.CharField(max_length=60, initial='Fee', label='Fee name')
    count = forms.IntegerField(min_value=1, max_value=24, initial=1, label='Number of installments')
    gap = forms.IntegerField(min_value=1, max_value=12, initial=1, label='Months between installments')
    amount = forms.DecimalField(max_digits=9, decimal_places=2, min_value=1, required=False, label='Amount per installment (Rs.)',
                                help_text='Leave empty to use the batch monthly fee.')
    first_due = forms.DateField(initial=date.today, widget=D(), label='First due date')
    def __init__(self, *a, **k):
        super().__init__(*a, **k); style(self)
    def clean(self):
        d = super().clean()
        if not d.get('batch') and not d.get('student'): raise forms.ValidationError('Choose a batch or a student.')
        return d
    def create(self):
        d = self.cleaned_data
        students = [d['student']] if d.get('student') else list(d['batch'].students.filter(active=True))
        made = 0
        for s in students:
            amt = d.get('amount') or (sum(b.default_fee for b in s.batches.filter(active=True)) if d.get('student') else d['batch'].default_fee)
            if not amt: continue
            for k in range(d['count']):
                title = f"{d['title']} {k + 1}/{d['count']}" if d['count'] > 1 else d['title']
                _, c = Installment.objects.get_or_create(student=s, title=title, due_date=add_months(d['first_due'], k * d['gap']), defaults={'amount': amt}); made += c
        return made, len(students)
