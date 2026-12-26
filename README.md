# Hot-Food

Modern food-delivery web application built with **Django 4.2 LTS** on **Python 3.13**.

## Features
- Editorial warm dark/cream storefront with category filtering, quick-add cards, and mobile-first responsive layout
- Slide-over cart drawer with asynchronous quantity updates (`+/-`) and item removal
- Promo/coupon code checkout (including `HOT50` for 50% off) and estimated delivery time badge
- Order confirmation emails (Celery + console fallback) and staff-only WeasyPrint PDF invoices
- Healthcheck endpoint (`GET /health/`) and WhiteNoise static file serving

## Local Setup (Python 3.13 & `uv`)

```powershell
uv venv --python "C:\Users\ab158\AppData\Roaming\uv\python\cpython-3.13-windows-x86_64-none\python.exe" .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe src\manage.py migrate
.venv\Scripts\python.exe src\manage.py seed_menu
.venv\Scripts\python.exe src\manage.py runserver
```

## Running Tests

```powershell
.venv\Scripts\python.exe -m pytest -v
```

## Production Environment Variables
- `DJANGO_ENV=production` (or `DJANGO_SETTINGS_MODULE=myproject.settings.production`)
- `SECRET_KEY`: Required when `DEBUG=False`
- `DEBUG`: `False` (default in production)
- `ALLOWED_HOSTS`: Comma-separated hostnames
- `CSRF_TRUSTED_ORIGINS`: Comma-separated origins (e.g. `https://example.com`)
- `DATABASE_URL` (or `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`; falls back to SQLite if unset)
- `CELERY_BROKER_URL`: Optional broker URL (defaults to eager local execution when unset)
- `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, `CONTACT_RECIPIENT_EMAIL`
- `ESTIMATED_DELIVERY_TIME`: Default `25-35 min`
- `SERVE_MEDIA`: Set `True` to serve `MEDIA_URL` via Django in single-container deployments
