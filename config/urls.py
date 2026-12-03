from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import include, path
from accounts.views import home
def admin_login(request, extra_context=None):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("admin:index")
        raise PermissionDenied
    return redirect("login")
admin.site.login = admin_login
urlpatterns = [
    path('', home, name='home'),
    path('secure-admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('expenses/', include('expenses.urls')),
]