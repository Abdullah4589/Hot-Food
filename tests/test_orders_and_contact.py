import inspect
import json
import smtplib
import sys
import types
from decimal import Decimal

import pytest
from django.core import mail
from django.core.mail import BadHeaderError
from django.urls import reverse

import orders.tasks
import orders.views
from myapp.models import Product
from orders.models import Order

VALID_ORDER_DATA = {
    'first_name': 'Amina',
    'last_name': 'Patel',
    'email': 'amina@example.com',
    'address': '42 Saffron Street',
    'postal_code': '94107',
    'city': 'San Francisco',
}


def _add_product_to_session(client, product, quantity=1):
    return client.post(
        reverse('cart:cart_api_add', args=[product.id]),
        data=json.dumps({'quantity': quantity}),
        content_type='application/json',
    )


@pytest.mark.django_db
class TestOrderCreateAndCoupons:
    def test_empty_cart_redirects_to_cart_detail(self, client):
        url = reverse('orders:order_create')
        assert url == '/orders/create/'

        get_resp = client.get(url)
        assert get_resp.status_code == 302
        assert get_resp.url == reverse('cart:cart_detail')

        post_resp = client.post(url, VALID_ORDER_DATA)
        assert post_resp.status_code == 302
        assert post_resp.url == reverse('cart:cart_detail')
        assert Order.objects.count() == 0

    def test_checkout_without_coupon_creates_order_and_clears_cart(
        self, client, product
    ):
        _add_product_to_session(client, product, quantity=2)

        resp = client.post(
            reverse('orders:order_create'),
            {**VALID_ORDER_DATA, 'coupon_code': ''},
        )
        assert resp.status_code == 200
        order = Order.objects.get()
        assert order.discount_percent == 0
        assert order.coupon_code == ''
        assert order.get_subtotal() == Decimal('29.00')
        assert order.get_discount() == Decimal('0.00')
        assert order.get_total_cost() == Decimal('29.00')
        assert len(mail.outbox) == 1

        state = client.get(reverse('cart:cart_api_state')).json()
        assert state['item_count'] == 0

    def test_checkout_with_hot50_via_form_uses_round_half_up_and_clears_session(
        self, client, category, coupon_hot50
    ):
        odd_dish = Product.objects.create(
            category=category,
            name='Saffron Tea',
            slug='saffron-tea',
            price='10.01',
            available=True,
        )
        _add_product_to_session(client, odd_dish, quantity=1)
        # Put a session coupon first to ensure everything clears after order
        client.post(
            reverse('cart:cart_api_coupon'),
            data=json.dumps({'code': 'HOT50'}),
            content_type='application/json',
        )

        resp = client.post(
            reverse('orders:order_create'),
            {**VALID_ORDER_DATA, 'coupon_code': ' hot50 '},
        )
        assert resp.status_code == 200
        order = Order.objects.get()
        assert order.coupon_code == 'HOT50'
        assert order.discount_percent == 50
        # 10.01 * 50 / 100 = 5.005 -> ROUND_HALF_UP => 5.01
        assert order.get_subtotal() == Decimal('10.01')
        assert order.get_discount() == Decimal('5.01')
        assert order.get_total_cost() == Decimal('5.00')

        state = client.get(reverse('cart:cart_api_state')).json()
        assert state['item_count'] == 0
        assert not state['coupon_code']

    def test_checkout_omitting_coupon_code_falls_back_to_session_coupon(
        self, client, product, coupon_hot50
    ):
        _add_product_to_session(client, product, quantity=1)
        client.post(
            reverse('cart:cart_api_coupon'),
            data=json.dumps({'code': 'HOT50'}),
            content_type='application/json',
        )

        # Legacy POST without coupon_code field should retain session coupon
        resp = client.post(reverse('orders:order_create'), VALID_ORDER_DATA)
        assert resp.status_code == 200
        order = Order.objects.get()
        assert order.coupon_code == 'HOT50'
        assert order.discount_percent == 50
        assert order.get_subtotal() == Decimal('14.50')
        assert order.get_discount() == Decimal('7.25')
        assert order.get_total_cost() == Decimal('7.25')

    def test_checkout_blank_coupon_code_overrides_session_coupon(
        self, client, product, coupon_hot50
    ):
        _add_product_to_session(client, product, quantity=1)
        client.post(
            reverse('cart:cart_api_coupon'),
            data=json.dumps({'code': 'HOT50'}),
            content_type='application/json',
        )

        resp = client.post(
            reverse('orders:order_create'),
            {**VALID_ORDER_DATA, 'coupon_code': ''},
        )
        assert resp.status_code == 200
        order = Order.objects.get()
        assert order.coupon_code == ''
        assert order.discount_percent == 0
        assert order.get_total_cost() == Decimal('14.50')

    def test_checkout_invalid_coupon_fails_form_validation(
        self, client, product
    ):
        _add_product_to_session(client, product, quantity=1)

        resp = client.post(
            reverse('orders:order_create'),
            {**VALID_ORDER_DATA, 'coupon_code': 'EXPIRED99'},
        )
        assert resp.status_code == 200
        assert Order.objects.count() == 0
        assert 'invalid' in resp.content.decode().lower() or 'expired' in resp.content.decode().lower()

    def test_celery_broker_failure_fallback_completes_checkout(
        self, client, product, settings, monkeypatch
    ):
        settings.CELERY_TASK_ALWAYS_EAGER = False
        _add_product_to_session(client, product, quantity=1)

        def boom(*args, **kwargs):
            raise RuntimeError('RabbitMQ unreachable')

        monkeypatch.setattr(orders.views.order_created, 'delay', boom)

        resp = client.post(
            reverse('orders:order_create'),
            {**VALID_ORDER_DATA, 'coupon_code': ''},
        )
        assert resp.status_code == 200
        assert Order.objects.count() == 1
        assert client.get(reverse('cart:cart_api_state')).json()['item_count'] == 0

    def test_eager_email_smtp_failure_fallback_completes_checkout(
        self, client, product, monkeypatch
    ):
        _add_product_to_session(client, product, quantity=1)

        def smtp_down(*args, **kwargs):
            raise OSError('SMTP connection refused')

        monkeypatch.setattr(orders.tasks, 'send_mail', smtp_down)

        resp = client.post(
            reverse('orders:order_create'),
            {**VALID_ORDER_DATA, 'coupon_code': ''},
        )
        assert resp.status_code == 200
        assert Order.objects.count() == 1


@pytest.mark.django_db
class TestAdminOrderPdfAndStartupFixes:
    def test_startup_fixes_preserved(self):
        tasks_src = inspect.getsource(orders.tasks)
        assert 'shared_task' in tasks_src

        views_module_src = inspect.getsource(orders.views)
        top_level_part = views_module_src.split('def admin_order_pdf', 1)[0]
        assert 'import weasyprint' not in top_level_part
        pdf_view_src = inspect.getsource(orders.views.admin_order_pdf)
        assert 'import weasyprint' in pdf_view_src

    def test_admin_order_pdf_requires_staff(
        self, client, auth_client, staff_client, monkeypatch
    ):
        order = Order.objects.create(**VALID_ORDER_DATA)
        pdf_url = reverse('orders:admin_order_pdf', args=[order.id])

        anon_resp = client.get(pdf_url)
        assert anon_resp.status_code == 302
        assert '/admin/login/' in anon_resp.url

        non_staff_resp = auth_client.get(pdf_url)
        assert non_staff_resp.status_code in (302, 403)
        if non_staff_resp.status_code == 302:
            assert '/admin/login/' in non_staff_resp.url

        class DummyHTML:
            def __init__(self, string):
                self.string = string

            def write_pdf(self, target, stylesheets=None):
                target.write(b'%PDF-1.4\n%Mocked\n')

        fake_weasyprint = types.SimpleNamespace(
            HTML=DummyHTML,
            CSS=lambda path: path,
        )
        monkeypatch.setitem(sys.modules, 'weasyprint', fake_weasyprint)

        staff_resp = staff_client.get(pdf_url)
        assert staff_resp.status_code == 200
        assert staff_resp['Content-Type'] == 'application/pdf'
        assert staff_resp.content.startswith(b'%PDF-1.4')


@pytest.mark.django_db
class TestContactFlow:
    def test_contact_get_renders_correct_form_action(self, client):
        url = reverse('contact:email')
        assert url == '/contact/email/'
        resp = client.get(url)
        assert resp.status_code == 200
        html = resp.content.decode()
        assert 'action="/contact/email/"' in html
        assert 'contact_process.php' not in html

    def test_contact_post_sends_email_and_redirects_to_success(self, client):
        resp = client.post(
            reverse('contact:email'),
            {
                'name': 'Maya Lin',
                'subject': 'Catering inquiry',
                'from_email': 'maya@example.com',
                'message': 'Do you deliver for 20 people?',
            },
        )
        assert resp.status_code == 302
        assert resp.url == reverse('contact:success')
        assert len(mail.outbox) == 1

        success_resp = client.get(resp.url)
        assert success_resp.status_code == 200
        assert 'Success! Thank you for your message.' in success_resp.content.decode()

    def test_contact_smtp_error_handled_gracefully(self, client, monkeypatch):
        import contact.views

        def smtp_fail(*args, **kwargs):
            raise smtplib.SMTPException('SMTP server unreachable')

        monkeypatch.setattr(contact.views, 'send_mail', smtp_fail)

        resp = client.post(
            reverse('contact:email'),
            {
                'name': 'Maya Lin',
                'subject': 'Hello',
                'from_email': 'maya@example.com',
                'message': 'Testing fallback',
            },
        )
        assert resp.status_code in (200, 302)
        assert resp.status_code != 500

    def test_contact_bad_header_error_handled_gracefully(
        self, client, monkeypatch
    ):
        import contact.views

        def bad_header(*args, **kwargs):
            raise BadHeaderError('Invalid header')

        monkeypatch.setattr(contact.views, 'send_mail', bad_header)

        resp = client.post(
            reverse('contact:email'),
            {
                'name': 'Maya Lin',
                'subject': 'Hello',
                'from_email': 'maya@example.com',
                'message': 'Testing header error',
            },
        )
        assert resp.status_code in (200, 400)
        assert resp.status_code != 500
