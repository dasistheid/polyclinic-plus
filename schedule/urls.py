
from django.urls import path

from . import views


app_name = "schedule"

urlpatterns = [
    path(
        "doctor/",
        views.doctor_schedule,
        name="doctor_schedule",
    ),
    path(
        "manage/",
        views.schedule_list,
        name="schedule_list",
    ),
    path(
        "manage/create/",
        views.schedule_create,
        name="schedule_create",
    ),
    path(
        "manage/<int:pk>/edit/",
        views.schedule_update,
        name="schedule_update",
    ),
    path(
        "manage/<int:pk>/cancel/",
        views.schedule_cancel,
        name="schedule_cancel",
    ),
]
