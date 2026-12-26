import json
import sys
import types
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from myapp.models import Product
from orders.models import Order


def _post_json(client, url, payload):
    return client.post(
        url,
        data=json.dumps(payload),
        content_type='application/json',
    )


@pytest.mark.django_db
class TestChallengerRegressions:
    def test_cart_api_add_respects_per_item_cap_and_allows_decrement(
        self, client, product
    ):
        """Adding 20 twice must not put cart in a >20 state that blocks delta=-1."""
        add_url = reverse('cart:cart_api_add', args=[product.id])
        update_url = reverse('cart:cart_api_update', args=[product.id])

        resp1 = _post_json(client, add_url, {'quantity': 20})
        assert resp1.status_code == 200
        assert resp1.json()['item_count'] == 20

        resp2 = _post_json(client, add_url, {'quantity': 20})
        if resp2.status_code == 200:
            assert resp2.json()['item_count'] <= 20

        dec_resp = _post_json(client, update_url, {'delta': -1})
        assert dec_resp.status_code == 200
        assert dec_resp.json()['item_count'] < 20

    def test_admin_order_pdf_requires_staff_with_isolated_clients(
        self, regular_user, staff_user, monkeypatch
    ):
        """Anonymous and non-staff clients must be redirected before importing weasyprint."""
        order = Order.objects.create(
            first_name='Amina',
            last_name='Patel',
            email='amina@example.com',
            address='42 Saffron Street',
            postal_code='94107',
            city='San Francisco',
        )
        pdf_url = reverse('orders:admin_order_pdf', args=[order.id])

        anon_client = Client()
        anon_resp = anon_client.get(pdf_url)
        assert anon_resp.status_code == 302
        assert '/admin/login/' in anon_resp.url

        non_staff_client = Client()
        non_staff_client.force_login(regular_user)
        non_staff_resp = non_staff_client.get(pdf_url)
        assert non_staff_resp.status_code in (302, 403)

        class DummyHTML:
            def __init__(self, string):
                self.string = string

            def write_pdf(self, target, stylesheets=None):
                target.write(b'%PDF-1.4\n%Mocked\n')

        monkeypatch.setitem(
            sys.modules,
            'weasyprint',
            types.SimpleNamespace(HTML=DummyHTML, CSS=lambda path: path),
        )

        staff_client = Client()
        staff_client.force_login(staff_user)
        staff_resp = staff_client.get(pdf_url)
        assert staff_resp.status_code == 200
        assert staff_resp['Content-Type'] == 'application/pdf'
        assert staff_resp.content.startswith(b'%PDF-1.4')

    @pytest.mark.parametrize(
        'price_str,expected_discount,expected_total',
        [
            ('9.99', '5.00', '4.99'),
            ('0.01', '0.01', '0.00'),
        ],
    )
    def test_hot50_round_half_up_on_odd_cent_prices(
        self, client, category, coupon_hot50, price_str, expected_discount, expected_total
    ):
        dish = Product.objects.create(
            category=category,
            name=f'Test Dish {price_str}',
            slug=f'test-dish-{price_str.replace(".", "-")}',
            price=Decimal(price_str),
            available=True,
        )
        _post_json(client, reverse('cart:cart_api_add', args=[dish.id]), {'quantity': 1})
        resp = _post_json(client, reverse('cart:cart_api_coupon'), {'code': ' hot50 '})
        assert resp.status_code == 200
        data = resp.json()
        assert data['discount_amount'] == expected_discount
        assert data['total'] == expected_total
