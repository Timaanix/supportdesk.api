#!/usr/bin/env bash
# Скрипт сборки для Render
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Бесплатный план Render без shell, поэтому админа создаём тут, из переменных
# DJANGO_SUPERUSER_USERNAME / DJANGO_SUPERUSER_EMAIL / DJANGO_SUPERUSER_PASSWORD.
# Если он уже есть (повторный деплой), команда ничего не делает.
python manage.py ensure_superuser
