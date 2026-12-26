from decimal import Decimal, ROUND_HALF_UP

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from myapp.models import Product


def compute_discount(subtotal, discount_percent):
    subtotal = Decimal(subtotal)
    if 0 < (discount_percent or 0) <= 100:
        return (subtotal * Decimal(discount_percent) / Decimal('100')).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
    return Decimal('0.00')


class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    discount_percent = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    active = models.BooleanField(default=True)
    description = models.CharField(max_length=160, blank=True, default='')

    class Meta:
        ordering = ('code',)

    def save(self, *args, **kwargs):
        self.code = (self.code or '').strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.code} ({self.discount_percent}%)'


def resolve_coupon(code):
    normalized = (code or '').strip().upper()
    if not normalized:
        return None, 0, None
    coupon = Coupon.objects.filter(code__iexact=normalized, active=True).first()
    if not coupon:
        return None, 0, f'Promo code "{normalized}" is invalid or expired.'
    return coupon.code, coupon.discount_percent, None


class Order(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    address = models.CharField(max_length=250)
    postal_code = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    coupon_code = models.CharField(max_length=50, blank=True, default='')
    discount_percent = models.PositiveSmallIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    paid = models.BooleanField(default=False)

    class Meta:
        ordering = ('-created',)

    def __str__(self):
        return f'Order {self.id}'

    def get_subtotal(self):
        return sum((item.get_cost() for item in self.items.all()), Decimal('0.00'))

    def get_discount(self):
        return compute_discount(self.get_subtotal(), self.discount_percent)

    def get_total_cost(self):
        return self.get_subtotal() - self.get_discount()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='order_items', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f'{self.id}'

    def get_cost(self):
        return self.price * self.quantity
