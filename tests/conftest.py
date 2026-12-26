import base64
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from myapp.models import Category, Product
from orders.models import Coupon

# Valid 1x1 transparent PNG
PNG_1X1_BYTES = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='
)


@pytest.fixture(autouse=True)
def isolate_runtime_settings(settings, tmp_path):
    """Isolate MEDIA_ROOT, email backend, and Celery eager mode per test."""
    media_dir = tmp_path / 'media'
    media_dir.mkdir(parents=True, exist_ok=True)
    settings.MEDIA_ROOT = media_dir
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.CELERY_TASK_EAGER_PROPAGATES = False


@pytest.fixture
def make_png_upload():
    def _factory(name='dish.png'):
        return SimpleUploadedFile(name, PNG_1X1_BYTES, content_type='image/png')

    return _factory


@pytest.fixture
def category(db):
    return Category.objects.create(name='Indian', slug='indian')


@pytest.fixture
def second_category(db):
    return Category.objects.create(name='Pizza', slug='pizza')


@pytest.fixture
def product(db, category, make_png_upload):
    return Product.objects.create(
        category=category,
        name='Hyderabadi Chicken Biriyani',
        slug='hyderabadi-chicken-biriyani',
        image=make_png_upload('biriyani.png'),
        description='Fragrant basmati rice with spiced chicken.',
        price='14.50',
        available=True,
    )


@pytest.fixture
def product_no_image(db, category):
    return Product.objects.create(
        category=category,
        name='Masala Papad',
        slug='masala-papad',
        description='Crisp lentil wafer topped with onion and tomato.',
        price='4.00',
        available=True,
    )


@pytest.fixture
def second_product(db, second_category, make_png_upload):
    return Product.objects.create(
        category=second_category,
        name='Pepperoni Sourdough Pizza',
        slug='pepperoni-sourdough-pizza',
        image=make_png_upload('pepperoni.png'),
        description='Wood-fired sourdough crust with crispy pepperoni.',
        price='16.00',
        available=True,
    )


@pytest.fixture
def unavailable_product(db, category):
    return Product.objects.create(
        category=category,
        name='Sold Out Special',
        slug='sold-out-special',
        description='Currently unavailable.',
        price='19.99',
        available=False,
    )


@pytest.fixture
def coupon_hot50(db):
    coupon, _ = Coupon.objects.get_or_create(
        code='HOT50',
        defaults={
            'discount_percent': 50,
            'active': True,
            'description': '50% off with code HOT50',
        },
    )
    if not coupon.active or coupon.discount_percent != 50:
        coupon.active = True
        coupon.discount_percent = 50
        coupon.save()
    return coupon


@pytest.fixture
def regular_user(django_user_model):
    return django_user_model.objects.create_user(
        username='customer',
        email='customer@example.com',
        password='strong-password-123',
    )


@pytest.fixture
def staff_user(django_user_model):
    return django_user_model.objects.create_user(
        username='staffmember',
        email='staff@example.com',
        password='strong-password-123',
        is_staff=True,
    )


from django.test import Client


@pytest.fixture
def auth_client(regular_user):
    c = Client()
    c.force_login(regular_user)
    return c


@pytest.fixture
def staff_client(staff_user):
    c = Client()
    c.force_login(staff_user)
    return c
