from django import forms
from .models import BorrowingRequest


class BorrowingRequestForm(forms.ModelForm):

    class Meta:
        model = BorrowingRequest
        fields = ["book"]
        widgets = {
            "book": forms.Select(attrs={"class": "form-control"})
        }