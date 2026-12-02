from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ExpenseForm
from .models import Expense


@login_required
def expense_list(request):
    expenses = Expense.objects.filter(owner=request.user)
    return render(request, "expenses/expense_list.html", {"expenses": expenses})


@login_required
def expense_create(request):
    form = ExpenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.owner = request.user
        expense.status = Expense.Status.PENDING
        expense.save()
        messages.success(request, "Expense submitted.")
        return redirect("expense_list")
    return render(request, "expenses/expense_form.html", {"form": form, "title": "New expense"})


@login_required
def expense_detail(request, pk):
    expense = get_object_or_404(Expense, pk=pk, owner=request.user)
    return render(request, "expenses/expense_detail.html", {"expense": expense})


@login_required
def expense_update(request, pk):
    expense = get_object_or_404(Expense, pk=pk, owner=request.user)
    if expense.status != Expense.Status.PENDING:
        messages.error(request, "Only pending expenses can be edited.")
        return redirect("expense_detail", pk=expense.pk)
    form = ExpenseForm(request.POST or None, instance=expense)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Expense updated.")
        return redirect("expense_detail", pk=expense.pk)
    return render(request, "expenses/expense_form.html", {"form": form, "title": "Edit expense"})


@login_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk, owner=request.user)
    if expense.status != Expense.Status.PENDING:
        messages.error(request, "Only pending expenses can be deleted.")
        return redirect("expense_detail", pk=expense.pk)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("expense_list")
    return render(request, "expenses/expense_confirm_delete.html", {"expense": expense})