
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/staticfiles

EXPOSE 10000

CMD ["sh", "-c", "python manage.py collectstatic --noinput && exec gunicorn polyclinic.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 2"]
