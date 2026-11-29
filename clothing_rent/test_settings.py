"""Настройки для запуска тестов на SQLite — без внешнего PostgreSQL."""

from .settings import *  # noqa: F401, E402

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'test_db.sqlite3',
    }
}
