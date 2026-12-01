# SWORD API

[![Tests](https://github.com/OdayAH/Sword-API/actions/workflows/tests.yml/badge.svg)](https://github.com/OdayAH/Sword-API/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy_2-D71F00?logo=sqlalchemy&logoColor=white)

REST API for **SWORD**, a services marketplace. Providers publish services (cleaning, repairs, maintenance and so on), customers browse them and send requests, and providers approve or decline those requests. Both sides get an email at each step.

This repository is the backend. The Next.js frontend is in **[Sword-Frontend](https://github.com/OdayAH/Sword-Frontend)**.

![Interactive API docs](docs/screenshots/api-docs.png)

## Highlights

- **Role-based access.** Two roles, customer and provider, checked on every endpoint. Providers manage only their own services and the requests made for them. Customers see and cancel only their own requests.
- **Token auth with real logout.** JWT access and refresh tokens are stored in a `personal_access_tokens` table and checked on every request, so logging out revokes the token on the server, not just in the browser.
- **Password hashing** with bcrypt.
- **Rate limiting** with SlowAPI, per client IP: 5 logins/min, 10 request creations or updates/min, 30 request reads/min.
- **Caching** of service and request listings in memory, with tag-based invalidation whenever the underlying data changes. Responses include an `X-Cache: HIT | MISS` header.
- **Email notifications** over SMTP (Mailtrap sandbox), sent as FastAPI background tasks so the response doesn't wait for the mail server.
- **Profile image uploads** checked by content type, extension and size (JPEG/PNG/WebP, 2 MB max) and served as static files.
- **Schema migrations** with Alembic.
- **Automated tests** with pytest and FastAPI's `TestClient`. The database session and the current user are replaced through dependency overrides, so the suite runs without a database. GitHub Actions runs it on every push.

## Business rules

| Rule | Where it's enforced |
| --- | --- |
| Only providers can create, edit or delete services, and only their own | `app/api/routers/services.py` |
| A customer can't request an inactive service, their own service, or one they already have a pending request for | `app/api/crud/requests.py` |
| Only the service's provider can approve or decline a request, and only while it is pending | `app/api/crud/requests.py` |
| A customer can cancel their own request while it is still pending | `app/api/crud/requests.py` |
| Users must be 18+, phone numbers 7–15 digits, passwords 8+ characters with an uppercase letter, a digit and a symbol | `app/schemas.py` |

## Tech stack

| Layer | Tools |
| --- | --- |
| API | FastAPI, Pydantic v2, Uvicorn |
| Data | PostgreSQL, SQLAlchemy 2 (typed `Mapped` models), Alembic |
| Auth & security | python-jose (JWT), bcrypt, SlowAPI |
| Testing | pytest, FastAPI `TestClient`, `unittest.mock` |
| CI | GitHub Actions |

## API overview

Full interactive docs are served at `/docs` (Swagger UI) and `/redoc` once the server is running.

| Area | Endpoints |
| --- | --- |
| Auth | `POST /auth/login` · `POST /auth/logout` · `GET /auth/roles` |
| Users | `POST /users` (register) · `GET/PUT/DELETE /users/me` · `POST/DELETE /users/me/profile-image` |
| Addresses | `GET/POST /addresses` · `GET/PUT/DELETE /addresses/{id}` |
| Services | `GET/POST /services` · `GET/PUT/DELETE /services/{id}` |
| Requests | `GET/POST /requests` · `GET/DELETE /requests/{id}` · `PUT /requests/{id}/status` |
| Health | `GET /health/db` |

## Project structure

```
app/
├── main.py              # App setup: CORS, rate limiter, routers, static uploads
├── api/
│   ├── auth.py          # Login, logout, roles
│   ├── routers/         # HTTP layer: users, addresses, services, requests
│   ├── controllers/     # Orchestration: role checks, background email tasks
│   └── crud/            # Database queries and cache invalidation
├── core/                # Config, JWT security, cache, rate limits, email
├── models/              # SQLAlchemy models
├── services/            # Token issuing and storage
└── schemas.py           # Pydantic request/response models and validation
alembic/versions/        # Migration history
tests/                   # pytest suite
```

## Running locally

**Requirements:** Python 3.12+ and PostgreSQL.

```bash
git clone https://github.com/OdayAH/Sword-API.git
cd Sword-API

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # then fill in your values
```

Create the database and the `SWORD` schema the tables live in, then apply the migrations:

```bash
psql -U postgres -c "CREATE DATABASE sword;"
psql -U postgres -d sword -c 'CREATE SCHEMA "SWORD";'
alembic upgrade head
```

Start the server:

```bash
uvicorn app.main:app --reload
```

The API is now at http://localhost:8000 and the docs at http://localhost:8000/docs.

Emails go to a [Mailtrap](https://mailtrap.io) sandbox inbox. Put your sandbox SMTP credentials in `.env` to see them.

## Running the tests

```bash
pytest
```

The tests mock the database and don't need a `.env` file.
