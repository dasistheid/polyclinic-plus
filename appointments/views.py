
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone

from .models import Schedule, Ticket, Visit
from patients.models import Patient, MedicalRecord
from core.models import Employee
from core.decorators import role_required


@login_required
def dashboard(request):
    try:
        employee = Employee.objects.select_related("role").get(
            user=request.user
        )
    except Employee.DoesNotExist:
        return render(
            request,
            "error.html",
            {"message": "Сотрудник не найден"}
        )

    context = {"employee": employee}

    if employee.role.name == "Регистратор":
        return render(
            request,
            "appointments/registrar_dashboard.html",
            context
        )

    if employee.role.name == "Врач":
        return redirect("schedule:doctor_schedule")

    if employee.role.name == "Главный врач":
        stats = (
            Visit.objects
            .values("doctor__fio")
            .annotate(
                total=Count("id"),
                no_shows=Count("id", filter=Q(is_no_show=True))
            )
            .order_by("doctor__fio")
        )

        context["stats"] = [
            {
                **item,
                "completed": item["total"] - item["no_shows"],
            }
            for item in stats
        ]

        return render(
            request,
            "appointments/head_doctor_dashboard.html",
            context
        )


    return render(request, "dashboard.html", context)


# Поиск талонов регистратором

@login_required
@role_required("Регистратор")
def ticket_search(request):
    tickets = (
        Ticket.objects
        .filter(
            status="free",
            schedule__status="active"
        )
        .select_related(
            "schedule",
            "schedule__staff",
            "schedule__office"
        )
        .order_by("appointment_time")
    )

    specialty = request.GET.get("specialty", "").strip()
    date_filter = request.GET.get("date", "").strip()
    patient_query = request.GET.get("patient_query", "").strip()

    if specialty:
        tickets = tickets.filter(
            schedule__staff__specialization__icontains=specialty
        )

    if date_filter:
        tickets = tickets.filter(
            schedule__work_date=date_filter
        )

    patient = None

    if patient_query:
        patient = (
            Patient.objects
            .filter(
                Q(fio__icontains=patient_query)
                | Q(oms_policy=patient_query)
            )
            .first()
        )

    context = {
        "tickets": tickets,
        "patient": patient,
        "specialty": specialty,
        "date_filter": date_filter,
        "patient_query": patient_query,
    }

    return render(
        request,
        "appointments/ticket_search.html",
        context
    )


# Бронирование талона

@login_required
@role_required("Регистратор")
def book_ticket(request, ticket_id):
    if request.method != "POST":
        return redirect("ticket_search")

    with transaction.atomic():
        ticket = get_object_or_404(
            Ticket.objects.select_for_update().select_related("schedule"),
            pk=ticket_id
        )

        if ticket.schedule.status != "active":
            messages.error(
                request,
                "Нельзя записать пациента: расписание отменено."
            )
            return redirect("ticket_search")

        if ticket.status != "free":
            messages.error(
                request,
                "Этот талон уже занят, отменён или недоступен."
            )
            return redirect("ticket_search")

        oms_policy = request.POST.get("oms_policy", "").strip()

        try:
            patient = Patient.objects.get(oms_policy=oms_policy)
        except Patient.DoesNotExist:
            messages.error(
                request,
                "Пациент с таким полисом ОМС не найден. "
                "Сначала зарегистрируйте пациента."
            )
            return redirect("ticket_search")

        ticket.patient = patient
        ticket.status = "booked"
        ticket.save(update_fields=["patient", "status"])

    messages.success(
        request,
        f"Пациент {patient.fio} успешно записан на приём."
    )

    return redirect(
        f"{redirect('ticket_search').url}?patient_query={patient.oms_policy}"
    )


# Журнал врача

@login_required
@role_required("Врач")
def doctor_journal(request):
    employee = request.user.employee
    today = timezone.localdate()

    tickets = (
        Ticket.objects
        .filter(
            schedule__staff=employee,
            appointment_time__date=today,
            status__in=["booked", "done", "no_show"],
            patient__isnull=False
        )
        .select_related(
            "patient",
            "schedule",
            "schedule__office"
        )
        .order_by("appointment_time")
    )

    return render(
        request,
        "appointments/doctor_journal.html",
        {
            "tickets": tickets,
            "today": today,
        }
    )


# Заполнение приёма и электронной медицинской карты

@login_required
@role_required("Врач")
def complete_visit(request, ticket_id):
    employee = request.user.employee

    ticket = get_object_or_404(
        Ticket.objects.select_related("patient", "schedule", "schedule__office"),
        pk=ticket_id,
        schedule__staff=employee,
        patient__isnull=False
    )

    if ticket.status not in ["booked", "done", "no_show"]:
        messages.error(
            request,
            "Этот талон нельзя обработать."
        )
        return redirect("doctor_journal")

    visit = Visit.objects.filter(ticket=ticket).first()

    emr = MedicalRecord.objects.filter(
        patient=ticket.patient
    ).first()

    if request.method == "POST":
        complaints = request.POST.get("complaints", "").strip()
        diagnosis = request.POST.get("diagnosis", "").strip()
        procedures = request.POST.get("procedures", "").strip()
        is_no_show = request.POST.get("is_no_show") == "on"

        with transaction.atomic():
            ticket = Ticket.objects.select_for_update().get(
                pk=ticket.pk
            )

            visit, created = Visit.objects.update_or_create(
                ticket=ticket,
                defaults={
                    "patient": ticket.patient,
                    "doctor": employee,
                    "complaints": complaints,
                    "diagnosis": diagnosis,
                    "procedures": procedures,
                    "is_no_show": is_no_show,
                }
            )

            ticket.status = "no_show" if is_no_show else "done"
            ticket.save(update_fields=["status"])

            emr, created = MedicalRecord.objects.get_or_create(
                patient=ticket.patient
            )

            emr.allergies = request.POST.get(
                "allergies",
                emr.allergies
            ).strip()

            emr.chronic_diseases = request.POST.get(
                "chronic_diseases",
                emr.chronic_diseases
            ).strip()

            emr.save(
                update_fields=["allergies", "chronic_diseases"]
            )

        messages.success(
            request,
            "Данные приёма успешно сохранены."
        )

        return redirect("doctor_journal")

    return render(
        request,
        "appointments/complete_visit.html",
        {
            "ticket": ticket,
            "visit": visit,
            "emr": emr,
        }
    )
