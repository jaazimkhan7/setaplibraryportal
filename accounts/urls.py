from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


app_name = "accounts"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html"
        ),
        name="login",
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    path("home/", views.home, name="home"),

    path(
    "admin-tools/",
    views.admin_tools,
    name="admin_tools",
),

path(
    "users/",
    views.user_list,
    name="user_list",
),

path(
    "users/create/",
    views.create_account,
    name="create_account",
),

path(
    "users/<int:user_id>/edit/",
    views.edit_account,
    name="edit_account",
),

path(
    "policies/",
    views.policy_settings,
    name="policy_settings",
),

]