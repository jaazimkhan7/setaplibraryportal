from django import forms
from .models import Requisition


class RequisitionForm(forms.ModelForm):

    class Meta:
        model = Requisition

        fields = [
            "title",
            "author",
            "isbn",
            "department",
            "quantity",
            "justification",
        ]

        widgets = {
            "justification": forms.Textarea(attrs={"rows": 4}),
        }


class RequisitionDecisionForm(forms.Form):

    status = forms.ChoiceField(
        choices=[
            ("Approved", "Approve"),
            ("Rejected", "Reject"),
        ]
    )

    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3})
    )

class MonthlyReportForm(forms.Form):

    month = forms.TypedChoiceField(
        choices=[
            (1, "January"),
            (2, "February"),
            (3, "March"),
            (4, "April"),
            (5, "May"),
            (6, "June"),
            (7, "July"),
            (8, "August"),
            (9, "September"),
            (10, "October"),
            (11, "November"),
            (12, "December"),
        ],
        coerce=int
    )

    year = forms.IntegerField(
        min_value=1900,
        max_value=2100
    )    

class DepartmentReportForm(forms.Form):

    department = forms.ChoiceField(
        required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        from catalogue.models import Book

        departments = (
            Book.objects.exclude(category="")
            .order_by("category")
            .values_list("category", flat=True)
            .distinct()
        )

        self.fields["department"].choices = [
            ("", "All Departments")
        ] + [
            (name, name) for name in departments
        ]