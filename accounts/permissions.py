from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


STUDENT = "Student"
LIBRARIAN = "Librarian"
ADMINISTRATOR = "Administrator"


def has_role(user, *roles):
    return (
        user.is_authenticated
        and user.is_active
        and user.groups.filter(name__in=roles).exists()
    )


def roles_required(*roles):

    def decorator(view_function):

        @wraps(view_function)
        def wrapped_view(request, *args, **kwargs):

            if not has_role(request.user, *roles):
                raise PermissionDenied

            return view_function(
                request, *args, **kwargs
            )

        return login_required(wrapped_view)

    return decorator