import os

DJANGO_ENV = os.environ.get('DJANGO_ENV', 'development').strip().lower()

if DJANGO_ENV == 'production':
    from .production import *  # noqa: F401, F403
else:
    from .development import *  # noqa: F401, F403
