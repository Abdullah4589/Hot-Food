import importlib
import sys
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.db import DatabaseError
from django.test import override_settings

REPO_ROOT = Path(__file__).resolve().parent.parent
BASELINE_TOTAL_LINES = 69472
BASELINE_NON_ADMIN_LINES = 42375
EXCLUDED_DIRS = {'.git', '.venv', '__pycache__', '.pytest_cache', 'static_root'}
BINARY_EXTENSIONS = {
    '.png',
    '.jpg',
    '.jpeg',
    '.gif',
    '.webp',
    '.ico',
    '.sqlite3',
    '.pyc',
    '.pyo',
    '.woff',
    '.woff2',
    '.ttf',
    '.eot',
    '.pdf',
}


def _load_fresh_production_module():
    sys.modules.pop('myproject.settings.production', None)
    return importlib.import_module('myproject.settings.production')


@pytest.mark.django_db
class TestHealthcheck:
    def test_healthcheck_returns_200_when_db_ok(self, client):
        resp = client.get('/health/')
        assert resp.status_code == 200
        assert resp.json() == {'status': 'ok', 'database': 'ok'}

    def test_healthcheck_returns_503_on_database_error(
        self, client, monkeypatch
    ):
        import myproject.views as root_views

        def failing_cursor():
            raise DatabaseError('connection lost')

        monkeypatch.setattr(root_views.connection, 'cursor', failing_cursor)

        resp = client.get('/health/')
        assert resp.status_code == 503
        assert resp.json() == {'status': 'error', 'database': 'unavailable'}


class TestProductionSettings:
    def test_missing_secret_key_when_debug_false_raises(self, monkeypatch):
        monkeypatch.setenv('DEBUG', 'False')
        monkeypatch.delenv('SECRET_KEY', raising=False)
        try:
            with pytest.raises(ImproperlyConfigured):
                _load_fresh_production_module()
        finally:
            sys.modules.pop('myproject.settings.production', None)

    def test_production_security_whitenoise_and_database_parsing(
        self, monkeypatch
    ):
        monkeypatch.setenv('DEBUG', 'False')
        monkeypatch.setenv('SECRET_KEY', 'test-production-secret-key-12345')
        monkeypatch.setenv('ALLOWED_HOSTS', 'hotfood.example.com,localhost')
        monkeypatch.delenv('DATABASE_URL', raising=False)
        monkeypatch.delenv('DB_NAME', raising=False)

        try:
            prod = _load_fresh_production_module()
            assert prod.DEBUG is False
            assert 'whitenoise.middleware.WhiteNoiseMiddleware' in prod.MIDDLEWARE
            assert (
                prod.STORAGES['staticfiles']['BACKEND']
                == 'whitenoise.storage.CompressedManifestStaticFilesStorage'
            )
            assert prod.SECURE_CONTENT_TYPE_NOSNIFF is True
            assert prod.X_FRAME_OPTIONS == 'DENY'
            assert prod.SECURE_HSTS_SECONDS == 31536000
            assert prod.SESSION_COOKIE_SECURE is True
            assert prod.CSRF_COOKIE_SECURE is True
            assert prod.SECURE_SSL_REDIRECT is True
            assert prod.SECURE_REDIRECT_EXEMPT == [r'^health/?$']
            assert (
                prod.DATABASES['default']['ENGINE']
                == 'django.db.backends.sqlite3'
            )

            # DB_NAME PostgreSQL configuration
            monkeypatch.setenv('DB_NAME', 'hotfood_db')
            monkeypatch.setenv('DB_USER', 'hotfood_user')
            prod_pg = _load_fresh_production_module()
            assert (
                prod_pg.DATABASES['default']['ENGINE']
                == 'django.db.backends.postgresql'
            )
            assert prod_pg.DATABASES['default']['NAME'] == 'hotfood_db'
            assert prod_pg.DATABASES['default']['USER'] == 'hotfood_user'

            # DATABASE_URL configuration
            monkeypatch.setenv(
                'DATABASE_URL',
                'postgres://u:p@db.internal:5432/hotfood_url_db',
            )
            prod_url = _load_fresh_production_module()
            assert prod_url.DATABASES['default']['NAME'] == 'hotfood_url_db'
            assert prod_url.DATABASES['default']['HOST'] == 'db.internal'
        finally:
            sys.modules.pop('myproject.settings.production', None)

    @pytest.mark.django_db
    def test_production_security_headers_and_ssl_redirect_behavior(
        self, client, monkeypatch
    ):
        monkeypatch.setenv('DEBUG', 'False')
        monkeypatch.setenv('SECRET_KEY', 'test-production-secret-key-12345')
        monkeypatch.setenv('ALLOWED_HOSTS', 'testserver,localhost')

        try:
            prod = _load_fresh_production_module()
            with override_settings(
                DEBUG=False,
                ALLOWED_HOSTS=['testserver', 'localhost'],
                SECURE_CONTENT_TYPE_NOSNIFF=prod.SECURE_CONTENT_TYPE_NOSNIFF,
                X_FRAME_OPTIONS=prod.X_FRAME_OPTIONS,
                SECURE_REFERRER_POLICY=prod.SECURE_REFERRER_POLICY,
                SECURE_SSL_REDIRECT=prod.SECURE_SSL_REDIRECT,
                SECURE_REDIRECT_EXEMPT=prod.SECURE_REDIRECT_EXEMPT,
                SECURE_HSTS_SECONDS=prod.SECURE_HSTS_SECONDS,
                SECURE_HSTS_INCLUDE_SUBDOMAINS=prod.SECURE_HSTS_INCLUDE_SUBDOMAINS,
                SECURE_HSTS_PRELOAD=prod.SECURE_HSTS_PRELOAD,
                SESSION_COOKIE_SECURE=prod.SESSION_COOKIE_SECURE,
                CSRF_COOKIE_SECURE=prod.CSRF_COOKIE_SECURE,
            ):
                # /health/ is exempt from SSL redirect
                health_resp = client.get('/health/')
                assert health_resp.status_code == 200

                # Non-HTTPS storefront request redirects to HTTPS
                http_resp = client.get('/')
                assert http_resp.status_code == 301
                assert http_resp.url.startswith('https://')

                # HTTPS storefront request succeeds with hardened headers
                https_resp = client.get('/', secure=True)
                assert https_resp.status_code == 200
                assert https_resp['X-Content-Type-Options'] == 'nosniff'
                assert https_resp['X-Frame-Options'] == 'DENY'
                assert 'max-age=31536000' in https_resp['Strict-Transport-Security']
        finally:
            sys.modules.pop('myproject.settings.production', None)


class TestCodeReduction:
    def test_dead_vendored_directories_removed(self):
        removed_dirs = [
            REPO_ROOT / 'src' / 'static' / 'admin',
            REPO_ROOT / 'src' / 'static' / 'vendors',
            REPO_ROOT / 'src' / 'static' / 'fonts',
            REPO_ROOT / 'src' / 'media' / 'products' / '2019',
            REPO_ROOT / 'src' / 'media' / 'products' / '2020',
        ]
        for path in removed_dirs:
            assert not path.exists(), f'Dead vendored directory still present: {path}'

    def test_repo_text_lines_reduced_by_over_60_percent(self):
        total_lines = 0
        for path in REPO_ROOT.rglob('*'):
            if not path.is_file():
                continue
            if any(part in EXCLUDED_DIRS for part in path.relative_to(REPO_ROOT).parts):
                continue
            if path.suffix.lower() in BINARY_EXTENSIONS:
                continue
            try:
                content = path.read_text(encoding='utf-8')
            except UnicodeDecodeError:
                continue
            total_lines += len(content.splitlines())

        reduction_vs_total = (BASELINE_TOTAL_LINES - total_lines) / BASELINE_TOTAL_LINES
        reduction_vs_non_admin = (
            BASELINE_NON_ADMIN_LINES - total_lines
        ) / BASELINE_NON_ADMIN_LINES

        assert reduction_vs_total > 0.60, (
            f'Expected >60% reduction from {BASELINE_TOTAL_LINES}, got {total_lines}'
        )
        assert reduction_vs_non_admin > 0.60, (
            f'Expected >60% reduction vs non-admin {BASELINE_NON_ADMIN_LINES}, got {total_lines}'
        )
        assert total_lines < 16000
