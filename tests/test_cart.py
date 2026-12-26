import json
from decimal import Decimal

import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.test import RequestFactory
from django.urls import reverse

from cart.cart import Cart


def _post_json(client, url, payload):
    return client.post(
        url,
        data=json.dumps(payload),
        content_type='application/json',
    )


@pytest.mark.django_db
class TestSyncCartRoutes:
    def test_cart_detail_empty_renders_200(self, client):
        url = reverse('cart:cart_detail')
        assert url == '/cart/'
        response = client.get(url)
        assert response.status_code == 200

    def test_cart_add_redirects_and_persists_item(self, client, product):
        add_url = reverse('cart:cart_add', args=[product.id])
        response = client.post(add_url, {'quantity': 2, 'update': False})
        assert response.status_code == 302
        assert response.url == reverse('cart:cart_detail')

        detail_resp = client.get(reverse('cart:cart_detail'))
        assert detail_resp.status_code == 200
        assert product.name in detail_resp.content.decode()

    def test_cart_add_ajax_returns_json(self, client, product):
        add_url = reverse('cart:cart_add', args=[product.id])
        response = client.post(
            add_url,
            {'quantity': 3, 'update': False},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        assert response.status_code == 200
        data = response.json()
        assert data['item_count'] == 3
        assert data['subtotal'] == '43.50'

    def test_cart_add_rejects_unavailable_product(
        self, client, unavailable_product
    ):
        add_url = reverse('cart:cart_add', args=[unavailable_product.id])
        response = client.post(add_url, {'quantity': 1, 'update': False})
        assert response.status_code == 404

    def test_cart_remove_redirects_and_removes_item(self, client, product):
        client.post(
            reverse('cart:cart_add', args=[product.id]),
            {'quantity': 2, 'update': False},
        )
        remove_url = reverse('cart:cart_remove', args=[product.id])
        response = client.post(remove_url)
        assert response.status_code == 302
        assert response.url == reverse('cart:cart_detail')

        state = client.get(reverse('cart:cart_api_state')).json()
        assert state['item_count'] == 0
        assert state['items'] == []


@pytest.mark.django_db
class TestAsyncCartDrawerAPIs:
    def test_cart_api_state_schema_when_empty(self, client, settings):
        response = client.get(reverse('cart:cart_api_state'))
        assert response.status_code == 200
        data = response.json()
        assert data['items'] == []
        assert data['item_count'] == 0
        assert data['subtotal'] == '0.00'
        assert not data['coupon_code']
        assert data['discount_percent'] == 0
        assert data['discount_amount'] == '0.00'
        assert data['total'] == '0.00'
        assert data['estimated_delivery'] == settings.ESTIMATED_DELIVERY_TIME

    def test_cart_api_add_and_update_delta_and_explicit_quantity(
        self, client, product, product_no_image
    ):
        # Add 2 via JSON
        resp = _post_json(
            client,
            reverse('cart:cart_api_add', args=[product.id]),
            {'quantity': 2},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data['item_count'] == 2
        assert data['subtotal'] == '29.00'
        assert data['items'][0]['product_id'] == product.id
        assert data['items'][0]['image_url'] == product.image.url

        # Increment via delta=+1
        resp = _post_json(
            client,
            reverse('cart:cart_api_update', args=[product.id]),
            {'delta': 1},
        )
        assert resp.status_code == 200
        assert resp.json()['item_count'] == 3

        # Decrement via delta=-2 -> quantity 1
        resp = _post_json(
            client,
            reverse('cart:cart_api_update', args=[product.id]),
            {'delta': -2},
        )
        assert resp.status_code == 200
        assert resp.json()['item_count'] == 1

        # Add absent valid item via cart_api_update with explicit quantity
        resp = _post_json(
            client,
            reverse('cart:cart_api_update', args=[product_no_image.id]),
            {'quantity': 4},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data['item_count'] == 5
        no_img_item = next(
            i for i in data['items'] if i['product_id'] == product_no_image.id
        )
        assert no_img_item['image_url'] in ('', None)

        # Updating to <= 0 removes the item
        resp = _post_json(
            client,
            reverse('cart:cart_api_update', args=[product.id]),
            {'delta': -1},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data['item_count'] == 4
        assert [i['product_id'] for i in data['items']] == [product_no_image.id]

    def test_cart_api_remove_is_idempotent(self, client, product):
        _post_json(
            client,
            reverse('cart:cart_api_add', args=[product.id]),
            {'quantity': 1},
        )
        remove_url = reverse('cart:cart_api_remove', args=[product.id])
        resp1 = _post_json(client, remove_url, {})
        assert resp1.status_code == 200
        assert resp1.json()['item_count'] == 0

        resp2 = _post_json(client, remove_url, {})
        assert resp2.status_code == 200
        assert resp2.json()['item_count'] == 0

    def test_cart_api_coupon_apply_trim_case_insensitive_clear_and_invalid(
        self, client, product, coupon_hot50
    ):
        _post_json(
            client,
            reverse('cart:cart_api_add', args=[product.id]),
            {'quantity': 1},
        )
        coupon_url = reverse('cart:cart_api_coupon')

        # Case-insensitive & whitespace-trimmed
        resp = _post_json(client, coupon_url, {'code': '  hot50  '})
        assert resp.status_code == 200
        data = resp.json()
        assert data['coupon_code'] == 'HOT50'
        assert data['discount_percent'] == 50
        assert data['subtotal'] == '14.50'
        assert data['discount_amount'] == '7.25'
        assert data['total'] == '7.25'

        # Clear with empty code
        resp = _post_json(client, coupon_url, {'code': '   '})
        assert resp.status_code == 200
        data = resp.json()
        assert not data['coupon_code']
        assert data['discount_percent'] == 0
        assert data['discount_amount'] == '0.00'
        assert data['total'] == '14.50'

        # Invalid code returns 400
        resp = _post_json(client, coupon_url, {'code': 'NOPE99'})
        assert resp.status_code == 400
        assert 'error' in resp.json()


@pytest.mark.django_db
class TestCartEdgeCasesAndPruning:
    def test_invalid_json_returns_400(self, client, product):
        resp = client.post(
            reverse('cart:cart_api_add', args=[product.id]),
            data='{not-valid-json',
            content_type='application/json',
        )
        assert resp.status_code == 400
        assert 'error' in resp.json()

    @pytest.mark.parametrize(
        'payload',
        [
            {'quantity': True},
            {'quantity': False},
            {'quantity': 'abc'},
            {'quantity': 1.5},
            {'quantity': 0},
            {'quantity': -2},
            {'quantity': 21},
        ],
    )
    def test_cart_api_add_rejects_invalid_quantities(
        self, client, product, payload
    ):
        resp = _post_json(
            client,
            reverse('cart:cart_api_add', args=[product.id]),
            payload,
        )
        assert resp.status_code == 400

    @pytest.mark.parametrize(
        'payload',
        [
            {},
            {'delta': True},
            {'quantity': False},
            {'delta': 'one'},
            {'quantity': 21},
            {'delta': 25},
        ],
    )
    def test_cart_api_update_rejects_invalid_inputs(
        self, client, product, payload
    ):
        resp = _post_json(
            client,
            reverse('cart:cart_api_update', args=[product.id]),
            payload,
        )
        assert resp.status_code == 400

    def test_stale_deleted_and_unavailable_products_pruned_consistently(
        self, client, product, second_product, coupon_hot50
    ):
        _post_json(
            client,
            reverse('cart:cart_api_add', args=[product.id]),
            {'quantity': 2},
        )
        _post_json(
            client,
            reverse('cart:cart_api_add', args=[second_product.id]),
            {'quantity': 1},
        )
        _post_json(
            client,
            reverse('cart:cart_api_coupon'),
            {'code': 'HOT50'},
        )

        # Make first product unavailable, delete second product
        product.available = False
        product.save()
        second_product.delete()

        state_resp = client.get(reverse('cart:cart_api_state'))
        assert state_resp.status_code == 200
        data = state_resp.json()
        assert data['items'] == []
        assert data['item_count'] == 0
        assert data['subtotal'] == '0.00'
        assert data['discount_amount'] == '0.00'
        assert data['total'] == '0.00'

    def test_cart_clear_safe_when_session_empty(self):
        rf = RequestFactory()
        request = rf.get('/')
        request.session = SessionStore()
        cart = Cart(request)
        cart.clear()
        assert len(cart) == 0
        assert cart.get_total_price() == Decimal('0.00')
