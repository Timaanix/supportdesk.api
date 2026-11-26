# SupportDesk API

Backend для обработки обращений в техническую поддержку. Пользователи создают обращения, следят за их статусом и переписываются с сотрудниками поддержки в комментариях. Менеджеры видят все обращения и меняют статусы.

Дипломный проект (WEPRO, Python Backend).

**Стек:** Python 3, Django, Django REST Framework, PostgreSQL, Simple JWT, django-filter, drf-spectacular (Swagger).

**Ссылки (после деплоя заменить на свои):**
- API: https://supportdesk-api-n86e.onrender.com/api/
- Swagger: https://supportdesk-api-n86e.onrender.com/api/docs/

## Что умеет

- регистрация, вход по JWT, обновление access-токена, `/auth/me/`
- обращения: создание, список, детали, редактирование и удаление (пока статус «новое»)
- статусы `new` → `in_progress` → `resolved`, меняет только менеджер
- категории обращений (отдельная модель, три штуки создаются миграцией)
- комментарии к обращениям
- фильтр по статусу и категории, поиск по названию, сортировка по дате, пагинация
- Swagger-документация
- дополнительно: назначение менеджера на обращение, статистика по статусам, тесты, Docker

## Роли

| Роль | Что может |
|---|---|
| Пользователь | видит только свои обращения, создаёт их, комментирует; пока обращение «новое» - редактирует и удаляет; статус менять не может |
| Менеджер поддержки | видит все обращения, меняет статус и исполнителя, комментирует, фильтрует по категориям и статусам |

Чужое обращение недоступно, даже если знаешь его id: придёт `403`. Все новые пользователи регистрируются как обычные, поле `role` из запроса игнорируется. Менеджеров создаёт админ через Django Admin.

## Быстрый старт

Рекомендуется Python 3.12 или 3.13. На самых свежих версиях (например 3.15) у некоторых пакетов может не быть готовых сборок под Windows, и pip начнёт собирать их из исходников - тогда проще поставить 3.12 или 3.13.

```bash
git clone <ссылка-на-репозиторий>
cd supportdesk

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # Windows: copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Дальше открыть http://127.0.0.1:8000/ - сразу попадёшь в Swagger. Админка: http://127.0.0.1:8000/admin/

По умолчанию проект работает на SQLite (файл `db.sqlite3`), никакие пароли не нужны. Чтобы работать на PostgreSQL, см. ниже.

## PostgreSQL и пароли

Приложение подключается к базе через одну переменную `DATABASE_URL`:

```
DATABASE_URL=postgres://ПОЛЬЗОВАТЕЛЬ:ПАРОЛЬ@ХОСТ:ПОРТ/ИМЯ_БАЗЫ
```

Если пароль содержит спецсимволы (`@`, `/`, `:`, `#`), их нужно закодировать (например `@` → `%40`), проще выбрать пароль из букв и цифр.

### Вариант 1. Docker (ничего вспоминать не надо)

```bash
docker compose up --build
```

Поднимется PostgreSQL 16 и приложение на http://localhost:8000. Логин, пароль и имя базы (`supportdesk` / `supportdesk` / `supportdesk`) уже прописаны в `docker-compose.yml`, наружу они не нужны. Миграции применятся сами. Суперпользователя создать так:

```bash
docker compose exec web python manage.py createsuperuser
```

Остановить: `docker compose down` (данные сохранятся), полностью с очисткой базы: `docker compose down -v`.

### Вариант 2. Свой локальный PostgreSQL, пароль забыт

Старый пароль восстанавливать не нужно, его можно просто заменить.

**Linux / macOS:**

```bash
sudo -u postgres psql
```

```sql
ALTER USER postgres PASSWORD 'newpass123';
CREATE USER supportdesk WITH PASSWORD 'supportdesk';
CREATE DATABASE supportdesk OWNER supportdesk;
\q
```

**Windows:**
1. Открыть `C:\Program Files\PostgreSQL\<версия>\data\pg_hba.conf`, в строках для `127.0.0.1` и `::1` заменить `scram-sha-256` (или `md5`) на `trust`.
2. Перезапустить службу `postgresql-x64-<версия>` (Win+R → `services.msc`).
3. Открыть SQL Shell (psql) или выполнить `psql -U postgres` и ввести те же SQL-команды, что выше.
4. Вернуть в `pg_hba.conf` прежнее значение и снова перезапустить службу.

После этого в `.env`:

```
DATABASE_URL=postgres://supportdesk:supportdesk@localhost:5432/supportdesk
```

И `python manage.py migrate`.

### Вариант 3. Деплой

На Render строку подключения подставляет сам сервис (см. ниже), вручную вводить пароль от базы не придётся.

## Аутентификация в Swagger

1. `POST /api/auth/register/` - создать пользователя.
2. `POST /api/auth/token/` - получить `access` и `refresh`.
3. Нажать **Authorize** в правом верхнем углу и вставить значение `access` (слово `Bearer` писать не нужно).
4. Теперь защищённые запросы выполняются от имени этого пользователя.

Access-токен живёт 30 минут, refresh - 7 дней. Новый access: `POST /api/auth/token/refresh/` с телом `{"refresh": "..."}`.

## Как создать менеджера

1. Зайти в `/admin/` под суперпользователем.
2. Пользователи → Добавить (или открыть существующего).
3. В блоке «Роль в SupportDesk» выбрать «Менеджер поддержки», сохранить.

Суперпользователь тоже работает как менеджер, поэтому для проверки можно использовать его.

## Endpoints

| Метод | URL | Описание |
|---|---|---|
| POST | `/api/auth/register/` | регистрация |
| POST | `/api/auth/token/` | вход, получение JWT |
| POST | `/api/auth/token/refresh/` | обновление токена |
| GET | `/api/auth/me/` | текущий пользователь |
| GET | `/api/tickets/` | список доступных обращений |
| POST | `/api/tickets/` | создать обращение |
| GET | `/api/tickets/{id}/` | детали обращения |
| PATCH | `/api/tickets/{id}/` | редактирование (автор) / смена статуса (менеджер) |
| DELETE | `/api/tickets/{id}/` | удаление нового обращения автором |
| GET | `/api/tickets/stats/` | количество обращений по статусам |
| GET | `/api/categories/` | список категорий |
| GET | `/api/tickets/{id}/comments/` | комментарии |
| POST | `/api/tickets/{id}/comments/` | добавить комментарий |

Документация: `/api/docs/`, схема OpenAPI: `/api/schema/`.

### Параметры списка обращений

| Параметр | Пример | Что делает |
|---|---|---|
| `status` | `?status=in_progress` | фильтр по статусу |
| `category` | `?category=1` | фильтр по id категории |
| `search` | `?search=пароль` | поиск по названию |
| `ordering` | `?ordering=-created_at` | сортировка по дате создания |
| `page`, `page_size` | `?page=2&page_size=20` | пагинация (по умолчанию 10, максимум 100) |

### Примеры запросов

```bash
# регистрация
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"username": "ivan", "email": "ivan@example.com", "password": "StrongPass123"}'

# токен
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "ivan", "password": "StrongPass123"}'

# создать обращение
curl -X POST http://127.0.0.1:8000/api/tickets/ \
  -H "Authorization: Bearer <access>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Не могу войти", "description": "Пишет неверный пароль", "category": 2}'

# менеджер меняет статус
curl -X PATCH http://127.0.0.1:8000/api/tickets/1/ \
  -H "Authorization: Bearer <access менеджера>" \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'
```

### Коды ответов

| Код | Когда |
|---|---|
| 200 / 201 / 204 | успех / создано / удалено |
| 400 | ошибка валидации (в теле - описание по полям) |
| 401 | нет токена или он недействителен |
| 403 | нет прав: чужое обращение, обращение уже не «новое», пользователь пытается сменить статус |
| 404 | обращение не найдено |

## Тесты

```bash
python manage.py test
```

Покрыты регистрация и JWT, права доступа (чужие обращения, смена статуса, редактирование и удаление только для «новых»), комментарии, фильтры, поиск, пагинация и статистика.

## Структура проекта

```
config/      настройки, корневые urls
accounts/    пользователь с ролью, регистрация, /auth/me/
tickets/     категории, обращения, комментарии, права, фильтры
build.sh, render.yaml   деплой на Render
Dockerfile, docker-compose.yml   запуск в Docker
```

## Деплой на Render

Самый простой способ:

1. Запушить проект на GitHub.
2. На https://render.com: **New → Blueprint**, выбрать репозиторий. Render прочитает `render.yaml`, создаст PostgreSQL и веб-сервис и сам подставит `DATABASE_URL` и `SECRET_KEY`.
3. В переменных сервиса задать `DJANGO_SUPERUSER_PASSWORD` (пароль админа). При сборке `build.sh` применит миграции и создаст суперпользователя `admin`.
4. После деплоя API доступен по адресу сервиса, Swagger - `/api/docs/`.

Если создавать вручную: сервис типа Web Service, Build Command `bash build.sh`, Start Command `gunicorn config.wsgi:application`, переменные `SECRET_KEY`, `DEBUG=0`, `DATABASE_URL` (Internal Database URL из созданной PostgreSQL), `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`.

Заметки:
- на бесплатном плане сервис «засыпает» без запросов, первый запрос после паузы может идти около минуты - лучше открыть Swagger заранее перед защитой;
- условия бесплатного тарифа базы данных (срок жизни и т.п.) стоит проверить на сайте Render до защиты.

На Railway схема похожая: добавить PostgreSQL, в сервис пробросить `DATABASE_URL`, задать `SECRET_KEY`, `DEBUG=0` и свой домен в `ALLOWED_HOSTS` и `CSRF_TRUSTED_ORIGINS` (с `https://`).

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | секретный ключ Django (обязателен при `DEBUG=0`) |
| `DEBUG` | `1` для разработки, `0` на сервере |
| `ALLOWED_HOSTS` | домены через запятую |
| `CSRF_TRUSTED_ORIGINS` | адреса с `https://` через запятую (для админки на сервере) |
| `DATABASE_URL` | подключение к PostgreSQL; если не задан - SQLite |

Файл `.env` с реальными значениями в репозиторий не добавляется (он в `.gitignore`), образец - `.env.example`.

## Что показать на защите

1. Регистрация и получение токена (Swagger → `register`, `token`).
2. Создание обращения, список своих обращений.
3. Попытка открыть чужое обращение: `403`.
4. Вход менеджером и смена статуса через `PATCH`.
5. Комментарий от пользователя и от менеджера.
6. Фильтр по статусу и категории, поиск по названию.
7. Работающий сервис на Render.
