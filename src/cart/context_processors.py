from django.conf import settings

from .cart import Cart


def cart(request):
    return {
        'cart': Cart(request),
        'estimated_delivery': settings.ESTIMATED_DELIVERY_TIME,
    }
