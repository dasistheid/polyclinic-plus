from django.db import models
from django.contrib.auth.models import User


class Role(models.Model):
    """Справочник ролей (К1)"""
    name = models.CharField(max_length=50, unique=True, verbose_name="Название роли")

    class Meta:
        verbose_name = "Роль"
        verbose_name_plural = "Роли"

    def __str__(self):
        return self.name


class Employee(models.Model):
    """Сотрудники (К3). Связывает пользователя Django с ролью"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Пользователь системы")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, verbose_name="Роль")
    fio = models.CharField(max_length=150, verbose_name="ФИО")
    specialization = models.CharField(max_length=100, blank=True, verbose_name="Специализация (для врачей)")
    is_active = models.BooleanField(default=True, verbose_name="Активен")

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"

    def __str__(self):
        return f"{self.fio} ({self.role.name})"