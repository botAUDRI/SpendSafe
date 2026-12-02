from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.urls import include, path

from accounts.views import home

admin.site.login = login_required(admin.site.login)

urlpatterns = [
    path('', home, name='home'),
    path('secure-admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('expenses/', include('expenses.urls')),
]