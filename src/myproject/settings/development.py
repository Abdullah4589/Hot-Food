import os
from .base import *  # noqa: F401, F403
from .base import _env_bool, _env_list

DEBUG = _env_bool('DEBUG', True)
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-hotfood-dev-only-key')
ALLOWED_HOSTS = _env_list('ALLOWED_HOSTS', ['127.0.0.1', 'localhost', 'testserver'])

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

STORAGES = {
    **STORAGES,
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}
