from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import RegistrationForm
from .models import User


def register(request):
    if request.user.is_authenticated:
        return redirect("/")

    form = RegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role = User.Role.EMPLOYEE   # always start with the lowest role
        user.save()
        messages.success(request, "Account created. You can now log in.")
        return redirect("login")

    return render(request, "accounts/register.html", {"form": form})


@login_required
def home(request):
    return render(request, "home.html")