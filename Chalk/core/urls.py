from django.contrib.auth import views as auth
from django.urls import path
from .auth import ThrottledLogin
from . import views as v, data_views as dv, licensing as lic
urlpatterns = [
    path('students/<int:pk>/', v.student, name='student'),
    path('notices/', v.notices, name='notices'),
    path('users/', v.users, name='users'),
    path('fees/plan/', v.fee_plan, name='fee_plan'),
    path('delete/<str:kind>/<int:pk>/', v.delete, name='delete'),
    path('institute/', v.institute, name='institute'),
    path('activate/', lic.activate, name='activate'),
    path('setup/', lic.setup, name='setup'),
    path('data/', dv.data, name='data'),
    path('data/export/', dv.export, name='export'),
    path('data/import/', dv.upload, name='import'),
    path('data/backup/', dv.backup_now, name='backup_now'),
    path('data/file/<str:kind>/<str:name>', dv.get_file, name='get_file'),
    path('quit/', dv.quit_app, name='quit'),
    path('login/', ThrottledLogin.as_view(), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('', v.dashboard, name='dashboard'),
    path('batches/', v.directory, name='directory'),
    path('form/<str:kind>/', v.drawer, name='drawer'),
    path('form/<str:kind>/<int:pk>/', v.drawer, name='drawer_edit'),
    path('attendance/', v.attendance, name='attendance'),
    path('fees/', v.fees, name='fees'),
    path('fees/<int:pk>/pay/', v.pay, name='pay'),
    path('receipt/<int:pk>/', v.receipt, name='receipt'),
    path('marks/', v.tests, name='marks'),
    path('marks/<int:pk>/', v.marks_entry, name='marks_entry'),
]
