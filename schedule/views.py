
from datetime import datetime, timedelta

from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from appointments.models import Schedule, Ticket
from core.models import Employee
from core.decorators import doctor_required, admin_required
from .forms import ScheduleForm


APPOINTMENT_DURATION_MINUTES = 15


def get_admin_employee(request):
    try:
        employee = Employee.objects.select_related("role").get(
            user=request.user,
            is_active=True,
        )
    except Employee.DoesNotExist:
        return None

    return employee


def generate_tickets(schedule, created_by):
    current_time = datetime.combine(
        schedule.work_date,
        schedule.start_time,
    )

    end_time = datetime.combine(
        schedule.work_date,
        schedule.end_time,
    )

    while current_time < end_time:
        appointment_time = timezone.make_aware(
            current_time,
            timezone.get_current_timezone(),
        )

        Ticket.objects.get_or_create(
            schedule=schedule,
            appointment_time=appointment_time,
            defaults={
                "created_by": created_by,
                "status": "free",
            },
        )

        current_time += timedelta(
            minutes=APPOINTMENT_DURATION_MINUTES
        )


@doctor_required
def doctor_schedule(request):
    employee = request.user.employee

    schedules = (
        Schedule.objects
        .filter(
            staff=employee,
            status="active",
        )
        .select_related("office", "staff")
        .order_by("work_date", "start_time")
    )

    return render(
        request,
        "schedule/doctor_schedule.html",
        {
            "schedules": schedules,
            "employee": employee,
        },
    )


@admin_required
def schedule_list(request):
    schedules = (
        Schedule.objects
        .select_related("staff", "office")
        .order_by("-work_date", "start_time")
    )

    return render(
        request,
        "schedule/schedule_list.html",
        {"schedules": schedules},
    )


@admin_required
def schedule_create(request):
    admin_employee = get_admin_employee(request)

    if admin_employee is None:
        messages.error(
            request,
            "Для создания расписания учётная запись администратора "
            "должна быть связана с активным сотрудником."
        )
        return redirect("schedule:schedule_list")

    if request.method == "POST":
        form = ScheduleForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                schedule = form.save(commit=False)
                schedule.status = "active"
                schedule.save()

                generate_tickets(schedule, admin_employee)

            messages.success(
                request,
                "Расписание создано, свободные талоны сгенерированы."
            )
            return redirect("schedule:schedule_list")
    else:
        form = ScheduleForm()

    return render(
        request,
        "schedule/schedule_form.html",
        {
            "form": form,
            "page_title": "Создание расписания",
        },
    )


@admin_required
def schedule_update(request, pk):
    admin_employee = get_admin_employee(request)

    if admin_employee is None:
        messages.error(
            request,
            "Не найдена активная запись сотрудника администратора."
        )
        return redirect("schedule:schedule_list")

    schedule = get_object_or_404(
        Schedule,
        pk=pk,
        status="active",
    )

    if schedule.ticket_set.exclude(
        status__in=["free", "cancelled"]
    ).exists():
        messages.error(
            request,
            "Нельзя изменить расписание: по нему уже есть "
            "занятые или обработанные талоны."
        )
        return redirect("schedule:schedule_list")

    if request.method == "POST":
        form = ScheduleForm(request.POST, instance=schedule)

        if form.is_valid():
            with transaction.atomic():
                schedule = form.save()

                schedule.ticket_set.filter(
                    status__in=["free", "cancelled"]
                ).delete()

                generate_tickets(schedule, admin_employee)

            messages.success(
                request,
                "Расписание обновлено. Талоны пересозданы."
            )
            return redirect("schedule:schedule_list")
    else:
        form = ScheduleForm(instance=schedule)

    return render(
        request,
        "schedule/schedule_form.html",
        {
            "form": form,
            "page_title": "Редактирование расписания",
        },
    )


@admin_required
def schedule_cancel(request, pk):
    if request.method != "POST":
        return redirect("schedule:schedule_list")

    with transaction.atomic():
        schedule = get_object_or_404(
            Schedule.objects.select_for_update(),
            pk=pk,
        )

        if schedule.status == "cancelled":
            messages.info(
                request,
                "Это расписание уже отменено."
            )
            return redirect("schedule:schedule_list")

        schedule.status = "cancelled"
        schedule.save(update_fields=["status"])

        schedule.ticket_set.filter(
            status="free"
        ).update(status="cancelled")

    messages.success(
        request,
        "Расписание отменено. Свободные талоны закрыты."
    )

    return redirect("schedule:schedule_list")
