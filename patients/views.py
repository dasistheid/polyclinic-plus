
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404

from core.decorators import role_required
from .forms import PatientForm
from .models import Patient, MedicalRecord


@role_required(
    "Регистратор",
    "Врач",
    "Главный врач",
    "Администратор",
)
def patient_list(request):
    patients = Patient.objects.all().order_by("fio")

    query = request.GET.get("q", "").strip()

    if query:
        patients = patients.filter(
            Q(fio__icontains=query) |
            Q(oms_policy__icontains=query)
        )

    context = {
        "patients": patients,
        "query": query,
    }

    return render(request, "patients/patient_list.html", context)


@role_required(
    "Регистратор",
    "Главный врач",
    "Администратор",
)
def patient_create(request):
    if request.method == "POST":
        form = PatientForm(request.POST)

        if form.is_valid():
            patient = form.save()

            messages.success(
                request,
                f"Пациент {patient.fio} успешно зарегистрирован."
            )

            return redirect("patients:detail", pk=patient.pk)
    else:
        form = PatientForm()

    return render(
        request,
        "patients/patient_form.html",
        {
            "form": form,
            "title": "Регистрация пациента",
            "button_text": "Зарегистрировать",
        },
    )


@role_required(
    "Регистратор",
    "Врач",
    "Главный врач",
    "Администратор",
)
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)

    medical_record = MedicalRecord.objects.filter(
        patient=patient
    ).first()

    return render(
        request,
        "patients/patient_detail.html",
        {
            "patient": patient,
            "medical_record": medical_record,
        },
    )


@role_required(
    "Регистратор",
    "Главный врач",
    "Администратор",
)
def patient_update(request, pk):
    patient = get_object_or_404(Patient, pk=pk)

    if request.method == "POST":
        form = PatientForm(request.POST, instance=patient)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Данные пациента успешно обновлены."
            )

            return redirect("patients:detail", pk=patient.pk)
    else:
        form = PatientForm(instance=patient)

    return render(
        request,
        "patients/patient_form.html",
        {
            "form": form,
            "title": "Редактирование данных пациента",
            "button_text": "Сохранить изменения",
            "patient": patient,
        },
    )
