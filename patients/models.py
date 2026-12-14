from django.db import models

class Patient(models.Model):
    """Пациенты (К4)"""
    fio = models.CharField(max_length=150, verbose_name="ФИО пациента")
    oms_policy = models.CharField(max_length=16, unique=True, verbose_name="Полис ОМС")
    birth_date = models.DateField(verbose_name="Дата рождения")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")

    class Meta:
        verbose_name = "Пациент"
        verbose_name_plural = "Пациенты"

    def __str__(self):
        return f"{self.fio} (ОМС: {self.oms_policy})"

class MedicalRecord(models.Model):
    """ЭМК (К5). Слабая сущность, PK = FK к Пациенту"""
    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, primary_key=True, verbose_name="Пациент")
    allergies = models.TextField(blank=True, verbose_name="Аллергии")
    chronic_diseases = models.TextField(blank=True, verbose_name="Хронические заболевания")

    class Meta:
        verbose_name = "Электронная медицинская карта"
        verbose_name_plural = "ЭМК"

    def __str__(self):
        return f"Карта: {self.patient.fio}"