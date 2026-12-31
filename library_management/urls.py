from django.urls import path
from . import views

app_name = "library_management"

urlpatterns = [

    path(
        "requisitions/create/",
        views.create_requisition,
        name="create_requisition",
    ),

    path(
        "requisitions/my/",
        views.my_requisitions,
        name="my_requisitions",
    ),

    path(
        "requisitions/manage/",
        views.manage_requisitions,
        name="manage_requisitions",
    ),

    path(
        "requisitions/<int:requisition_id>/process/",
        views.process_requisition,
        name="process_requisition",
    ),

    path(
        "reports/monthly/",
        views.monthly_report,
        name="monthly_report",
    ),

    path(
        "dashboard/",
        views.dashboard,
        name="dashboard",
    ),

    path(
        "reports/departments/",
        views.department_report,
        name="department_report",
    ),

]