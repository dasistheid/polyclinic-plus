from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime

from .models import Schedule, Ticket, Visit, Office
from patients.models import Patient, MedicalRecord
from core.models import Employee
from core.decorators import role_required


# --- ДАШБОРД (Маршрутизация по ролям) ---
@login_required
def dashboard(request):
    try:
        employee = Employee.objects.get(user=request.user)
    except Employee.DoesNotExist:
        return render(request, 'error.html', {'message': 'Сотрудник не найден'})

    context = {'employee': employee}
    if employee.role.name == 'Регистратор':
        return render(request, 'appointments/registrar_dashboard.html', context)
    elif employee.role.name == 'Врач':
        context['today_visits'] = Visit.objects.filter(
            doctor=employee, visit_date=timezone.now().date()
        ).select_related('patient', 'ticket')
        return render(request, 'appointments/doctor_dashboard.html', context)
    elif employee.role.name == 'Главный врач':
        context['stats'] = Visit.objects.values('doctor__fio').annotate(
            total=Count('id'), no_shows=Count('id', filter=Q(is_no_show=True))
        )
        return render(request, 'appointments/head_doctor_dashboard.html', context)

    return render(request, 'dashboard.html', context)


# --- СЦЕНАРИЙ РЕГИСТРАТОРА: ПОИСК И ЗАПИСЬ ---
@login_required
@role_required('Регистратор')
def ticket_search(request):
    """Поиск свободных талонов по ФИО, ОМС, специализации и дате"""
    tickets = Ticket.objects.filter(status='free', schedule__status='active').select_related(
        'schedule', 'schedule__staff', 'schedule__office'
    )

    # Фильтры
    specialty = request.GET.get('specialty', '')
    date_filter = request.GET.get('date', '')
    patient_query = request.GET.get('patient_query', '')  # ФИО или ОМС

    if specialty:
        tickets = tickets.filter(schedule__staff__specialization__icontains=specialty)
    if date_filter:
        tickets = tickets.filter(schedule__work_date=date_filter)

    # Если ищем конкретного пациента, чтобы показать его текущие записи
    patient = None
    if patient_query:
        patient = Patient.objects.filter(
            Q(fio__icontains=patient_query) | Q(oms_policy=patient_query)
        ).first()

    context = {
        'tickets': tickets,
        'patient': patient,
        'specialty': specialty,
        'date_filter': date_filter,
        'patient_query': patient_query
    }
    return render(request, 'appointments/ticket_search.html', context)


@login_required
@role_required('Регистратор')
@transaction.atomic  # КРИТИЧНО: Защита от двойной записи (целостность данных из ТЗ)
def book_ticket(request, ticket_id):
    """Запись пациента на прием. Блокирует строку в БД до конца транзакции."""
    ticket = get_object_or_404(Ticket, id=ticket_id)

    # Блокируем талон для обновления (SELECT FOR UPDATE)
    ticket = Ticket.objects.select_for_update().get(id=ticket_id)

    if ticket.status != 'free':
        return render(request, 'appointments/ticket_error.html', {'message': 'Талон уже занят или отменен!'})

    if request.method == 'POST':
        oms_policy = request.POST.get('oms_policy')
        try:
            patient = Patient.objects.get(oms_policy=oms_policy)
        except Patient.DoesNotExist:
            return render(request, 'appointments/ticket_error.html',
                          {'message': 'Пациент с таким ОМС не найден. Сначала зарегистрируйте его.'})

        ticket.patient = patient
        ticket.status = 'booked'
        ticket.save()
        return redirect('ticket_search')

    return render(request, 'appointments/book_ticket.html', {'ticket': ticket})


# --- СЦЕНАРИЙ ВРАЧА: ЖУРНАЛ И ЭМК ---
@login_required
@role_required('Врач')
def doctor_journal(request):
    """Журнал посещений врача на сегодня"""
    today = timezone.now().date()
    visits = Visit.objects.filter(doctor__user=request.user, visit_date=today).select_related('patient', 'ticket')
    return render(request, 'appointments/doctor_journal.html', {'visits': visits})


@login_required
@role_required('Врач')
def complete_visit(request, visit_id):
    """Заполнение данных визита и ЭМК. Отметка неявки."""
    visit = get_object_or_404(Visit, id=visit_id, doctor__user=request.user)

    if request.method == 'POST':
        visit.complaints = request.POST.get('complaints', '')
        visit.diagnosis = request.POST.get('diagnosis', '')
        visit.procedures = request.POST.get('procedures', '')
        visit.is_no_show = request.POST.get('is_no_show') == 'on'
        visit.save()

        # Обновляем статус талона
        visit.ticket.status = 'no_show' if visit.is_no_show else 'done'
        visit.ticket.save()

        # Обновляем ЭМК пациента (если есть данные)
        emr, created = MedicalRecord.objects.get_or_create(patient=visit.patient)
        if request.POST.get('allergies'):
            emr.allergies = request.POST.get('allergies')
        if request.POST.get('chronic_diseases'):
            emr.chronic_diseases = request.POST.get('chronic_diseases')
        emr.save()

        return redirect('doctor_journal')

    # Получаем текущую ЭМК для предзаполнения
    try:
        emr = MedicalRecord.objects.get(patient=visit.patient)
    except MedicalRecord.DoesNotExist:
        emr = None

    return render(request, 'appointments/complete_visit.html', {'visit': visit, 'emr': emr})