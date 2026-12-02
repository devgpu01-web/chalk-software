from django import forms
from .models import Batch, Student, Installment, Payment, Test

D = lambda: forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')

class Styled(forms.ModelForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            if not isinstance(f.widget, forms.CheckboxSelectMultiple):
                f.widget.attrs['class'] = 'field'

class BatchForm(Styled):
    class Meta: model = Batch; fields = ['name', 'subject', 'timing', 'default_fee']

class StudentForm(Styled):
    class Meta:
        model = Student; fields = ['name', 'batches', 'phone', 'parent_whatsapp']
        widgets = {'batches': forms.CheckboxSelectMultiple}

class InstallmentForm(Styled):
    class Meta:
        model = Installment; fields = ['student', 'title', 'amount', 'due_date']
        widgets = {'due_date': D()}

class TestForm(Styled):
    class Meta:
        model = Test; fields = ['title', 'batch', 'subject', 'max_marks', 'date']
        widgets = {'date': D()}

class PaymentForm(Styled):
    class Meta:
        model = Payment; fields = ['amount', 'mode', 'paid_on']
        widgets = {'paid_on': D()}
    def __init__(self, *a, inst=None, **k):
        super().__init__(*a, **k); self.inst = inst
    def clean_amount(self):
        a = self.cleaned_data['amount']
        if a <= 0 or a > self.inst.balance:
            raise forms.ValidationError(f'Enter an amount up to {self.inst.balance}')
        return a
