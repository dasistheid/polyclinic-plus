from functools import wraps
from django.shortcuts import redirect
from core.models import Employee

def role_required(role_name):
    """Декоратор для проверки роли сотрудника"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            try:
                employee = Employee.objects.get(user=request.user)
                if employee.role.name == role_name and employee.is_active:
                    return view_func(request, *args, **kwargs)
            except Employee.DoesNotExist:
                pass
            # Если роль не совпадает или сотрудника нет - редирект на дашборд или ошибку
            return redirect('dashboard')
        return _wrapped_view
    return decorator