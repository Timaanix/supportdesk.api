# SupportDesk API

Backend для обработки обращений в техническую поддержку пользователи создают обращения следят за их статусом и пишут комментарии менеджеры видят все обращения и меняют статусы.

Дипломный проект (WEPRO, Python Backend).

**Стек:** Python, Django, Django REST Framework, PostgreSQL, Simple JWT, django-filter, drf-spectacular (Swagger).

## Ссылки

- Сервер: https://supportdesk-api-n86e.onrender.com
- Swagger: https://supportdesk-api-n86e.onrender.com/api/docs/

## Установка и запуск

```bash
git clone https://github.com/Timaanix/supportdesk.api.git
cd supportdesk.api
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

В файле `.env` задать `SECRET_KEY` (любая длинная строка) после запуска Swagger открывается на http://127.0.0.1:8000/api/docs/

Локально проект работает на SQLite на сервере используется PostgreSQL (строка подключения в переменной `DATABASE_URL`).

## Роли

- **Пользователь** видит только свои обращения создаёт их и комментирует менять статус не может.
- **Менеджер** видит все обращения и меняет их статус менеджеров создаёт админ через Django Admin (`/admin/`).