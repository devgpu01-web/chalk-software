from django.contrib import admin
from . import models
for m in (models.Batch, models.Student, models.Installment, models.Payment, models.Test): admin.site.register(m)
