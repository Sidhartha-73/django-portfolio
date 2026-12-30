#!/usr/bin/env bash
set -euo pipefail
export DJANGO_DEBUG=false

# Persistent disks are mounted at runtime on managed hosting services.
python manage.py migrate --noinput
exec gunicorn config.wsgi:application --no-control-socket --bind "${BIND_ADDRESS:-127.0.0.1}:${PORT:-8000}"
