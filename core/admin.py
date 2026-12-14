
from django.contrib import admin
from .models import Role, Employee


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "fio",
        "user",
        "role",
        "specialization",
        "is_active",
    )

    list_filter = ("role", "is_active")
    search_fields = (
        "fio",
        "user__username",
        "specialization",
    )

    list_select_related = ("user", "role")

    fields = (
        "user",
        "fio",
        "role",
        "specialization",
        "is_active",
    )
