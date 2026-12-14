from django.db import models
from core.models import Employee
from patients.models import Patient

class Office(models.Model):
    """Кабинеты (К2)"""
    office_number = models.CharField(max_length=20, verbose_name="Номер кабинета")
    building = models.CharField(max_length=50, blank=True, verbose_name="Корпус")

    class Meta:
        verbose_name = "Кабинет"
        verbose_name_plural = "Кабинеты"

    def __str__(self):
        return f"Каб. {self.office_number}"

class Schedule(models.Model):
    """Расписание (К6)"""
    staff = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='schedules', verbose_name="Врач")
    office = models.ForeignKey(Office, on_delete=models.CASCADE, verbose_name="Кабинет")
    work_date = models.DateField(verbose_name="Дата приема")
    start_time = models.TimeField(verbose_name="Время начала")
    end_time = models.TimeField(verbose_name="Время окончания")
    STATUS_CHOICES = [('active', 'Активно'), ('cancelled', 'Отменено')]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name="Статус")

    class Meta:
        verbose_name = "Запись в расписании"
        verbose_name_plural = "Расписание"

    def __str__(self):
        return f"{self.staff.fio} - {self.work_date} {self.start_time}"

class Ticket(models.Model):
    """Талон (К7). Слабая сущность"""
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, verbose_name="Расписание")
    patient = models.ForeignKey(Patient, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Пациент")
    created_by = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='created_tickets', verbose_name="Создал")
    appointment_time = models.DateTimeField(verbose_name="Точное время записи")
    STATUS_CHOICES = [
        ('free', 'Свободный'), ('booked', 'Занятый'),
        ('cancelled', 'Отменён'), ('no_show', 'Неявка'), ('done', 'Выполнен')
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='free', verbose_name="Статус")

    class Meta:
        verbose_name = "Талон"
        verbose_name_plural = "Талоны"

    def __str__(self):
        return f"Талон #{self.id} на {self.appointment_time.strftime('%d.%m %H:%M')}"

class Visit(models.Model):
    """Посещение (К8)"""
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, verbose_name="Талон")
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, verbose_name="Пациент")
    doctor = models.ForeignKey(Employee, on_delete=models.PROTECT, verbose_name="Врач")
    visit_date = models.DateField(auto_now_add=True, verbose_name="Дата фактического посещения")
    complaints = models.TextField(blank=True, verbose_name="Жалобы")
    diagnosis = models.CharField(max_length=255, blank=True, verbose_name="Диагноз")
    procedures = models.TextField(blank=True, verbose_name="Назначенные процедуры")
    is_no_show = models.BooleanField(default=False, verbose_name="Факт неявки")

    class Meta:
        verbose_name = "Посещение"
        verbose_name_plural = "Журнал посещений"

    def __str__(self):
        return f"Прием {self.patient.fio} у {self.doctor.fio}"