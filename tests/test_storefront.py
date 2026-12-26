from pathlib import Path

import pytest
from django.core.management import call_command
from django.urls import reverse

from myapp.models import Category, Product
from orders.models import Coupon


@pytest.mark.django_db
class TestStorefrontRoutes:
    def test_product_list_renders_available_only(
        self, client, product, product_no_image, unavailable_product
    ):
        url = reverse('myapp:product_list')
        assert url == '/'

        response = client.get(url)
        assert response.status_code == 200
        body = response.content.decode()
        assert product.name in body
        assert product_no_image.name in body
        assert unavailable_product.name not in body

    def test_product_list_by_category_filters_correctly(
        self, client, category, product, second_product, unavailable_product
    ):
        url = reverse('myapp:product_list_by_category', args=[category.slug])
        response = client.get(url)
        assert response.status_code == 200
        body = response.content.decode()
        assert product.name in body
        assert second_product.name not in body
        assert unavailable_product.name not in body

    def test_product_list_unknown_category_returns_404(self, client, db):
        url = reverse('myapp:product_list_by_category', args=['nonexistent-cat'])
        response = client.get(url)
        assert response.status_code == 404

    def test_product_detail_with_image(self, client, product):
        url = reverse('myapp:product_detail', args=[product.id, product.slug])
        response = client.get(url)
        assert response.status_code == 200
        body = response.content.decode()
        assert product.name in body
        assert product.image.url in body
        assert str(product.price) in body

    def test_product_detail_without_image_does_not_error(
        self, client, product_no_image
    ):
        url = reverse(
            'myapp:product_detail',
            args=[product_no_image.id, product_no_image.slug],
        )
        response = client.get(url)
        assert response.status_code == 200
        assert product_no_image.name in response.content.decode()

    @pytest.mark.parametrize(
        'use_unavailable,bad_slug',
        [
            (True, False),
            (False, True),
        ],
    )
    def test_product_detail_404_for_unavailable_or_missing(
        self, client, unavailable_product, use_unavailable, bad_slug
    ):
        if use_unavailable:
            url = reverse(
                'myapp:product_detail',
                args=[unavailable_product.id, unavailable_product.slug],
            )
        else:
            url = reverse('myapp:product_detail', args=[999999, 'missing-dish'])
        response = client.get(url)
        assert response.status_code == 404

    def test_redesigned_editorial_ui_markers_and_no_legacy_bloat(
        self, client, product, settings
    ):
        response = client.get(reverse('myapp:product_list'))
        assert response.status_code == 200
        html = response.content.decode()
        lower_html = html.lower()

        assert settings.ESTIMATED_DELIVERY_TIME in html
        assert 'HOT50' in html
        assert 'id="cart-drawer"' in html or "id='cart-drawer'" in html
        assert 'bootstrap.css' not in lower_html
        assert 'jquery' not in lower_html
        assert 'contact_process.php' not in lower_html


@pytest.mark.django_db
class TestSeedMenuCommand:
    def test_seed_menu_is_idempotent_and_creates_media_and_coupon(
        self, client, settings
    ):
        call_command('seed_menu')
        cat_count_1 = Category.objects.count()
        prod_count_1 = Product.objects.count()
        coupon_count_1 = Coupon.objects.filter(code__iexact='HOT50').count()

        assert cat_count_1 >= 5
        assert prod_count_1 >= 8
        assert coupon_count_1 == 1

        coupon = Coupon.objects.get(code__iexact='HOT50')
        assert coupon.discount_percent == 50
        assert coupon.active is True

        # Second invocation must not duplicate categories, products, or coupons
        call_command('seed_menu')
        assert Category.objects.count() == cat_count_1
        assert Product.objects.count() == prod_count_1
        assert Coupon.objects.filter(code__iexact='HOT50').count() == 1

        # Verify every seeded product has a real PNG image file under MEDIA_ROOT
        media_root = Path(settings.MEDIA_ROOT)
        seeded_products = Product.objects.filter(available=True)
        assert seeded_products.exists()
        for dish in seeded_products:
            assert dish.image
            image_path = media_root / dish.image.name
            assert image_path.is_file(), f'Missing seeded image: {image_path}'
            assert image_path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
