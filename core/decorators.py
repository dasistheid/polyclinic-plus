
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponseForbidden


REGISTRAR = "Регистратор"
DOCTOR = "Врач"
CHIEF_PHYSICIAN = "Главный врач"
ADMINISTRATOR = "Администратор"


def get_employee(user):
    """Возвращает активную запись сотрудника для пользователя."""
    if not user.is_authenticated:
        return None

    try:
        employee = user.employee
    except ObjectDoesNotExist:
        return None

    if not employee.is_active:
        return None

    return employee


def has_role(user, role_name):
    """Проверяет наличие у пользователя указанной роли."""
    employee = get_employee(user)

    if employee is None:
        return False

    return employee.role.name.strip().casefold() == role_name.casefold()


def is_registrar(user):
    return has_role(user, REGISTRAR)


def is_doctor(user):
    return has_role(user, DOCTOR)


def is_chief_physician(user):
    return has_role(user, CHIEF_PHYSICIAN)


def is_admin(user):
    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return has_role(user, ADMINISTRATOR)


def role_required(*allowed_roles):
    """
    Ограничивает доступ к представлению указанными ролями.
    Неавторизованных пользователей перенаправляет на страницу входа.
    Авторизованным пользователям без нужной роли возвращает HTTP 403.
    """

    def decorator(view_func):

        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            user = request.user

            if user.is_superuser:
                return view_func(request, *args, **kwargs)

            employee = get_employee(user)

            if employee is None:
                return HttpResponseForbidden(
                    "Учетная запись сотрудника неактивна или не найдена."
                )

            current_role = employee.role.name.strip().casefold()

            allowed = {
                role.strip().casefold()
                for role in allowed_roles
            }

            if current_role not in allowed:
                return HttpResponseForbidden(
                    "У вас недостаточно прав для доступа к этой странице."
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def registrar_required(view_func):
    return role_required(REGISTRAR)(view_func)


def doctor_required(view_func):
    return role_required(DOCTOR)(view_func)


def chief_physician_required(view_func):
    return role_required(CHIEF_PHYSICIAN)(view_func)


def admin_required(view_func):
    return role_required(ADMINISTRATOR)(view_func)
