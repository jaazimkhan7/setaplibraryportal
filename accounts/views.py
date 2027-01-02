from .models import get_policy
from .forms import LibraryPolicyForm
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db import transaction

from .forms import (
    CreateAccountForm,
    EditAccountForm,
)

from .permissions import (
    roles_required,
    has_role,
    ADMINISTRATOR,
    STUDENT,
    LIBRARIAN,
)


User = get_user_model()


@login_required
def home(request):
    return render(
        request,
        "accounts/home.html",
        {
            "is_admin": has_role(
                request.user, ADMINISTRATOR
            ),
            "is_librarian": has_role(
                request.user, LIBRARIAN
            ),
        },
    )


@roles_required(ADMINISTRATOR)
def admin_tools(request):
    return render(
        request,
        "accounts/admin_tools.html",
    )


def managed_users():
    return (
        User.objects.filter(
            groups__name__in=[STUDENT, LIBRARIAN],
            is_superuser=False,
            is_staff=False,
        )
        .exclude(groups__name=ADMINISTRATOR)
        .distinct()
        .prefetch_related("groups")
        .order_by("username")
    )


@roles_required(ADMINISTRATOR)
def user_list(request):
    return render(
        request,
        "accounts/user_list.html",
        {"users": managed_users()},
    )


@roles_required(ADMINISTRATOR)
def create_account(request):

    if request.method == "POST":

        form = CreateAccountForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                user = form.save()

                group = Group.objects.get(
                    name=form.cleaned_data["role"]
                )

                user.groups.set([group])

            return redirect("accounts:user_list")

    else:
        form = CreateAccountForm()

    return render(
        request,
        "accounts/form.html",
        {
            "form": form,
            "title": "Create Account",
        },
    )


@roles_required(ADMINISTRATOR)
def edit_account(request, user_id):

    user = get_object_or_404(
        managed_users(),
        pk=user_id,
    )

    if request.method == "POST":

        form = EditAccountForm(
            request.POST,
            instance=user,
        )

        if form.is_valid():

            with transaction.atomic():

                user = form.save()

                group = Group.objects.get(
                    name=form.cleaned_data["role"]
                )

                user.groups.set([group])

            return redirect("accounts:user_list")

    else:

        current_role = user.groups.filter(
            name__in=[STUDENT, LIBRARIAN]
        ).first()

        form = EditAccountForm(
            instance=user,
            initial={
                "role": current_role.name
                if current_role else ""
            },
        )

    return render(
        request,
        "accounts/form.html",
        {
            "form": form,
            "title": "Edit Account",
        },
    )


@roles_required(ADMINISTRATOR)
def policy_settings(request):

    policy = get_policy()

    if request.method == "POST":

        form = LibraryPolicyForm(
            request.POST,
            instance=policy,
        )

        if form.is_valid():

            form.save()

            return redirect(
                "accounts:policy_settings"
            )

    else:

        form = LibraryPolicyForm(
            instance=policy
        )

    return render(
        request,
        "accounts/policy_settings.html",
        {"form": form},
    )