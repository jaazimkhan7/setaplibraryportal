from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .permissions import STUDENT, LIBRARIAN


User = get_user_model()

ROLE_CHOICES = [
    (STUDENT, "Student"),
    (LIBRARIAN, "Librarian"),
]


class CreateAccountForm(UserCreationForm):

    role = forms.ChoiceField(
        choices=ROLE_CHOICES
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "password1",
            "password2",
        ]


class EditAccountForm(forms.ModelForm):

    role = forms.ChoiceField(
        choices=ROLE_CHOICES
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "is_active",
        ]