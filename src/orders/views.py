import logging
from pathlib import Path

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string

from cart.cart import Cart

from .forms import OrderCreateForm
from .models import Order, OrderItem, resolve_coupon
from .tasks import order_created

logger = logging.getLogger(__name__)


def _dispatch_order_email(order_id):
    try:
        if getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', True):
            order_created(order_id)
        else:
            order_created.delay(order_id)
    except Exception:
        logger.warning(
            'Failed to dispatch order confirmation email for order %s',
            order_id,
            exc_info=True,
        )


def order_create(request):
    cart = Cart(request)
    if len(cart) == 0:
        return redirect('cart:cart_detail')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if 'coupon_code' in request.POST:
                raw_code = form.cleaned_data.get('coupon_code', '')
            else:
                raw_code = cart.coupon_code or ''
            resolved_code, discount_percent, _ = resolve_coupon(raw_code)
            order.coupon_code = resolved_code or ''
            order.discount_percent = discount_percent
            order.save()

            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['price'],
                    quantity=item['quantity'],
                )

            cart.clear()
            _dispatch_order_email(order.id)
            return render(request, 'order/ordered.html', {'order': order})
    else:
        initial = {'coupon_code': cart.coupon_code} if cart.coupon_code else None
        form = OrderCreateForm(initial=initial)

    return render(request, 'order/order.html', {'cart': cart, 'form': form})


@staff_member_required
def admin_order_pdf(request, order_id):
    import weasyprint

    order = get_object_or_404(Order, id=order_id)
    html = render_to_string('order/pdf.html', {'order': order})
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'filename=order_{order.id}.pdf'

    css_path = finders.find('css/pdf.css')
    if not css_path and settings.STATICFILES_DIRS:
        candidate = Path(settings.STATICFILES_DIRS[0]) / 'css' / 'pdf.css'
        if candidate.exists():
            css_path = str(candidate)
    stylesheets = [weasyprint.CSS(css_path)] if css_path else []
    weasyprint.HTML(string=html).write_pdf(response, stylesheets=stylesheets)
    return response
