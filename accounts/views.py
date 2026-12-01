from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render

from .forms import RegistrationForm
from .models import User

LOGIN_ERROR = "Invalid username or password, or the account is temporarily locked."


def register(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = RegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role = User.Role.EMPLOYEE  
        user.save()
        messages.success(request, "Account created. You can now log in.")
        return redirect("login")

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    error = None

    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")

        account = User.objects.filter(username=username).first()
        user = authenticate(request, username=username, password=password)

        if account is not None and account.is_locked:
            error = LOGIN_ERROR
        elif user is not None:
            user.reset_failed_logins()
            login(request, user)
            return redirect("home")
        else:
            if account is not None:
                account.register_failed_login()   
            error = LOGIN_ERROR

    form = AuthenticationForm(request)
    return render(request, "accounts/login.html", {"form": form, "error": error})


@login_required
def home(request):
    return render(request, "home.html")