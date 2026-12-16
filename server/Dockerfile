FROM python:3.15.2-slim-trixie

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip

RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

# Production start: entrypoint.sh runs migrate and collectstatic, then Gunicorn.
# docker-compose.yml (development) overrides this with Django's runserver, so the image
# is production by default and nobody serves real traffic with runserver by accident.
CMD ["sh", "entrypoint.sh"]
