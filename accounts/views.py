from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .audit import log_event
from .decorators import role_required
from .forms import RegistrationForm
from .models import AuditLog, User
from expenses.models import Expense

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
            log_event(request, AuditLog.Action.LOGIN_FAILED, account, "Login attempt while locked")
            error = LOGIN_ERROR
        elif user is not None:
            user.reset_failed_logins()
            login(request, user)
            log_event(request, AuditLog.Action.LOGIN_SUCCESS, user)
            return redirect("home")
        else:
            log_event(request, AuditLog.Action.LOGIN_FAILED, account, f"Username tried: {username}")
            if account is not None:
                account.register_failed_login()
                if account.is_locked:
                    log_event(request, AuditLog.Action.ACCOUNT_LOCKED, account)
            error = LOGIN_ERROR

    form = AuthenticationForm(request)
    return render(request, "accounts/login.html", {"form": form, "error": error})

@login_required
def home(request):
    mine = Expense.objects.filter(owner=request.user)
    approved = mine.filter(status=Expense.Status.APPROVED)
    context = {
        "pending_count": mine.filter(status=Expense.Status.PENDING).count(),
        "approved_count": approved.count(),
        "rejected_count": mine.filter(status=Expense.Status.REJECTED).count(),
        "approved_total": approved.aggregate(total=Sum("amount"))["total"] or 0,
        "recent": mine[:5],
    }
    if request.user.is_manager or request.user.is_admin_role:
        context["to_review"] = (
            Expense.objects.filter(status=Expense.Status.PENDING)
            .exclude(owner=request.user)
            .count()
        )
    return render(request, "home.html", context)

@login_required
@role_required("ADMIN")
def user_list(request):
    users = User.objects.order_by("username")
    return render(request, "accounts/user_list.html", {"users": users, "roles": User.Role.choices})


@login_required
@role_required("ADMIN")
@require_POST
def change_role(request, pk):
    target = get_object_or_404(User, pk=pk)
    new_role = request.POST.get("role")

    if target == request.user:
        messages.error(request, "You cannot change your own role.")
    elif new_role not in User.Role.values:
        messages.error(request, "Invalid role.")
    else:
        target.role = new_role
        target.save(update_fields=["role"])
        log_event(request, AuditLog.Action.ROLE_CHANGED, request.user, f"{target.username} set to {new_role}")
        messages.success(request, f"{target.username} is now {target.get_role_display()}.")
    return redirect("user_list")