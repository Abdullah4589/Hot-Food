import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Order

logger = logging.getLogger(__name__)


@shared_task
def order_created(order_id):
    """Send an e-mail notification when an order is created."""
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        logger.warning('Cannot send confirmation email; Order %s does not exist.', order_id)
        return 0

    subject = f'Order nr. {order.id}'
    message = (
        f'Dear {order.first_name},\n\n'
        f'You have successfully placed an order. Your order id is {order.id}.'
    )
    if order.coupon_code and order.discount_percent:
        message += (
            f'\nPromo code {order.coupon_code} ({order.discount_percent}% off) was applied.'
        )
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '') or 'admin@hotfood.com'
    return send_mail(subject, message, from_email, [order.email])
