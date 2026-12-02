from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["title", "category", "amount", "expense_date", "description"]
        widgets = {
            "expense_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_expense_date(self):
        date = self.cleaned_data["expense_date"]
        today = timezone.localdate()
        if date > today:
            raise forms.ValidationError("The date cannot be in the future.")
        if date < today - timedelta(days=365):
            raise forms.ValidationError("Expenses older than one year cannot be claimed.")
        return date