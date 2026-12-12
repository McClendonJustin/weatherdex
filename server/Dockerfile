FROM python:3.15.2-slim-trixie

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip

RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

# RUN python manage.py collectstatic --noinput

# Django Server
CMD [ "python", "manage.py", "runserver", "0.0.0.0:8000" ]

# Later for Gunicorn
# CMD ["sh", "-c", "python manage.py migrate && gunicorn ecom_proj.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2"]