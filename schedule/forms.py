
from datetime import datetime, timedelta

from django import forms
from django.db.models import Q

from appointments.models import Schedule
from core.models import Employee


class ScheduleForm(forms.ModelForm):
    class Meta:
        model = Schedule
        fields = [
            "staff",
            "office",
            "work_date",
            "start_time",
            "end_time",
        ]
        widgets = {
            "staff": forms.Select(attrs={"class": "form-select"}),
            "office": forms.Select(attrs={"class": "form-select"}),
            "work_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),
            "start_time": forms.TimeInput(
                attrs={
                    "class": "form-control",
                    "type": "time",
                }
            ),
            "end_time": forms.TimeInput(
                attrs={
                    "class": "form-control",
                    "type": "time",
                }
            ),
        }
        labels = {
            "staff": "Врач",
            "office": "Кабинет",
            "work_date": "Дата приёма",
            "start_time": "Время начала",
            "end_time": "Время окончания",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["staff"].queryset = (
            Employee.objects
            .filter(
                is_active=True,
                role__name="Врач",
            )
            .select_related("role")
            .order_by("fio")
        )

    def clean(self):
        cleaned_data = super().clean()

        staff = cleaned_data.get("staff")
        office = cleaned_data.get("office")
        work_date = cleaned_data.get("work_date")
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        if not all([staff, office, work_date, start_time, end_time]):
            return cleaned_data

        if start_time >= end_time:
            self.add_error(
                "end_time",
                "Время окончания должно быть позже времени начала."
            )
            return cleaned_data

        start = datetime.combine(work_date, start_time)
        end = datetime.combine(work_date, end_time)

        duration = end - start

        if duration.total_seconds() % (15 * 60) != 0:
            self.add_error(
                "end_time",
                "Продолжительность расписания должна быть кратна 15 минутам."
            )

        from django.utils import timezone

        if work_date < timezone.localdate():
            self.add_error(
                "work_date",
                "Нельзя создать расписание на прошедшую дату."
            )

        conflicting_schedules = (
            Schedule.objects
            .filter(
                work_date=work_date,
                status="active",
                start_time__lt=end_time,
                end_time__gt=start_time,
            )
            .exclude(pk=self.instance.pk)
            .filter(
                Q(staff=staff) | Q(office=office)
            )
        )

        if conflicting_schedules.exists():
            self.add_error(
                None,
                "В выбранное время у врача или кабинета уже есть расписание."
            )

        return cleaned_data
