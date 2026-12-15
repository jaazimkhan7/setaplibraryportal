from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from .permissions import (
    roles_required,
    has_role,
    ADMINISTRATOR,
)


@login_required
def home(request):
    return render(
        request,
        "accounts/home.html",
        {
            "is_admin": has_role(
                request.user, ADMINISTRATOR
            )
        },
    )


@roles_required(ADMINISTRATOR)
def admin_tools(request):
    return render(
        request,
        "accounts/admin_tools.html",
    )