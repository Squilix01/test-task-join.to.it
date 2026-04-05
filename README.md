# REST API для керування подіями

REST API для керування подіями (конференції, мітапи тощо) на Django + DRF.

## Що реалізовано

- Модель події: `title`, `description`, `date`, `location`, `organizer`
- CRUD для подій
- Реєстрація користувача
- JWT-автентифікація (`access` + `refresh`)
- Реєстрація/скасування реєстрації на подію
- Пошук, фільтрація та сортування подій
- Swagger / ReDoc / OpenAPI схема
- Email-повідомлення після реєстрації на подію
- Docker + Docker Compose

## Технології

- Python 3.12
- Django 6
- Django REST Framework
- `djangorestframework-simplejwt`
- `drf-spectacular`
- `django-filter`
- Poetry
- Docker / Docker Compose

## Швидкий старт (Poetry)

1. Встановити залежності:

```bash
poetry install
```

2. Створити `.env` з шаблону:

```bash
cp .env.example .env
```

Для PowerShell:

```powershell
Copy-Item .env.example .env
```

3. Застосувати міграції:

```bash
poetry run python manage.py migrate
```

4. Запустити сервер:

```bash
poetry run python manage.py runserver
```

API буде доступне на `http://127.0.0.1:8000`.

## Швидкий старт (Docker Compose)

1. Створити `.env`:

```bash
cp .env.example .env
```

2. Запустити проєкт:

```bash
docker compose up --build
```


Важливо: для PostgreSQL у `docker-compose.yml` не використані fallback-значення. Перед запуском в `.env` повинні бути заповнені заповнені:
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`

## Документація API

- Swagger UI: `/api/docs/`
- ReDoc: `/api/redoc/`
- OpenAPI schema: `/api/schema/`

## Тести

Запуск тестів локально:

```bash
poetry run python manage.py test
```

Під час `docker compose up --build` тести запускаються автоматично на етапі збірки image. Якщо тести падають, збірка також завершується помилкою.

## Основні ендпоінти

### Auth

- `POST /api/auth/register/` — реєстрація користувача
- `POST /api/auth/token/` — отримати `access` і `refresh`
- `POST /api/auth/token/refresh/` — оновити `access` по `refresh`
- `GET /api/auth/me/` — поточний користувач (потрібен `access`)

Важливо:

- У заголовок `Authorization` передається тільки `access`:
  `Bearer <access_token>`
- `refresh` використовується тільки в тілі `POST /api/auth/token/refresh/`

### Events

- `GET /api/events/` — список подій 
- `POST /api/events/` — створити подію 
- `GET /api/events/{id}/` — деталі події
- `PUT /api/events/{id}/` — повне оновлення 
- `PATCH /api/events/{id}/` — часткове оновлення 
- `DELETE /api/events/{id}/` — видалення 
### Реєстрації на події

- `POST /api/events/{id}/register/` — зареєструватися на подію
- `DELETE /api/events/{id}/unregister/` — скасувати реєстрацію
- `GET /api/events/my-registrations/` — мої реєстрації

## Пошук, фільтрація, сортування

`GET /api/events/` підтримує:

- `?search=conference`
- `?location__icontains=kyiv`
- `?date__gte=2026-01-01T00:00:00Z`
- `?date__lte=2026-12-31T23:59:59Z`
- `?ordering=date` або `?ordering=-created_at`

## Email-повідомлення

Після успішної реєстрації на подію користувач отримує email.

За замовчуванням у `.env.example` вказаний console backend (`django.core.mail.backends.console.EmailBackend`) листи виводяться у логи. 
