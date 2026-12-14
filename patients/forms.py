
from django import forms

from .models import Patient


class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            "fio",
            "oms_policy",
            "birth_date",
            "phone",
        ]

        widgets = {
            "fio": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Фамилия Имя Отчество",
            }),
            "oms_policy": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Номер полиса ОМС",
            }),
            "birth_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "+7...",
            }),
        }

        labels = {
            "fio": "ФИО пациента",
            "oms_policy": "Полис ОМС",
            "birth_date": "Дата рождения",
            "phone": "Телефон",
        }
