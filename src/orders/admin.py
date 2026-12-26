from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import Coupon, Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product']


def order_pdf(obj):
    url = reverse('orders:admin_order_pdf', args=[obj.id])
    return format_html('<a href="{}">PDF</a>', url)


order_pdf.short_description = 'Invoice'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'first_name',
        'last_name',
        'email',
        'address',
        'postal_code',
        'city',
        'coupon_code',
        'discount_percent',
        'paid',
        'created',
        'updated',
        order_pdf,
    ]
    list_filter = ['paid', 'created', 'updated']
    inlines = [OrderItemInline]


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percent', 'active', 'description']
    list_filter = ['active']
    list_editable = ['discount_percent', 'active']
    search_fields = ['code', 'description']
