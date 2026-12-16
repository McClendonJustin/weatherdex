#!/bin/sh
# Production start-up for the backend container (the Dockerfile's default command).
# Runs each time the container starts, then hands the process over to Gunicorn.
# `set -e` stops the script if any step fails, so a failed migration never leads to a
# half-working server.
set -e

# Brings the database up to date. Safe to repeat: it does nothing when there is nothing new.
python manage.py migrate --noinput

# Copies the admin's CSS/JS into STATIC_ROOT (a volume Nginx reads from).
python manage.py collectstatic --noinput

# `exec` makes Gunicorn the main process so Docker's stop signals reach it directly.
# 3 workers suits a small server; they log requests to the container's output.
exec gunicorn task_api.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --access-logfile -
