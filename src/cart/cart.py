from decimal import Decimal

from django.conf import settings

from myapp.models import Product
from orders.models import compute_discount, resolve_coupon

MAX_ITEM_QUANTITY = 20


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart

    def _prune_stale(self):
        valid_ids = [int(pid) for pid in self.cart.keys() if str(pid).isdigit()]
        products = Product.objects.filter(id__in=valid_ids, available=True)
        products_by_id = {str(product.id): product for product in products}
        stale_keys = [pid for pid in list(self.cart.keys()) if pid not in products_by_id]
        if stale_keys:
            for key in stale_keys:
                del self.cart[key]
            self.save()
        return products_by_id

    def add(self, product, quantity=1, update_quantity=False):
        quantity = int(quantity)
        if update_quantity and quantity <= 0:
            self.remove(product)
            return
        if not update_quantity and quantity <= 0:
            return

        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {'quantity': 0, 'price': str(product.price)}
        if update_quantity:
            self.cart[product_id]['quantity'] = min(MAX_ITEM_QUANTITY, quantity)
        else:
            self.cart[product_id]['quantity'] = min(
                MAX_ITEM_QUANTITY, self.cart[product_id]['quantity'] + quantity
            )
        self.save()

    def save(self):
        if hasattr(self.session, 'modified'):
            self.session.modified = True

    def remove(self, product):
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def __iter__(self):
        products_by_id = self._prune_stale()
        for product_id, item_data in list(self.cart.items()):
            product = products_by_id.get(product_id)
            if not product:
                continue
            item = item_data.copy()
            item['product'] = product
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            yield item

    def __len__(self):
        self._prune_stale()
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        self._prune_stale()
        return sum(
            (Decimal(item['price']) * item['quantity'] for item in self.cart.values()),
            Decimal('0.00'),
        )

    @property
    def coupon_code(self):
        raw = self.session.get('coupon_code', '')
        if not raw:
            return ''
        resolved_code, _, _ = resolve_coupon(raw)
        if not resolved_code:
            self.session.pop('coupon_code', None)
            self.save()
            return ''
        return resolved_code

    def set_coupon(self, code):
        resolved_code, _, error = resolve_coupon(code)
        if error:
            return False, error
        if not resolved_code:
            self.clear_coupon()
            return True, None
        self.session['coupon_code'] = resolved_code
        self.save()
        return True, None

    def clear_coupon(self):
        if 'coupon_code' in self.session:
            self.session.pop('coupon_code', None)
            self.save()

    def get_discount_percent(self):
        code = self.coupon_code
        if not code:
            return 0
        _, discount_percent, _ = resolve_coupon(code)
        return discount_percent

    def get_discount(self):
        return compute_discount(self.get_total_price(), self.get_discount_percent())

    def get_total_price_after_discount(self):
        return self.get_total_price() - self.get_discount()

    def to_dict(self):
        items = []
        for item in self:
            product = item['product']
            items.append({
                'product_id': product.id,
                'name': product.name,
                'slug': product.slug,
                'url': product.get_absolute_url(),
                'image_url': product.image.url if product.image else '',
                'price': f"{item['price']:.2f}",
                'quantity': item['quantity'],
                'total_price': f"{item['total_price']:.2f}",
            })
        subtotal = self.get_total_price()
        discount_percent = self.get_discount_percent()
        discount_amount = compute_discount(subtotal, discount_percent)
        total = subtotal - discount_amount
        return {
            'items': items,
            'item_count': sum(i['quantity'] for i in items),
            'subtotal': f'{subtotal:.2f}',
            'coupon_code': self.coupon_code,
            'discount_percent': discount_percent,
            'discount_amount': f'{discount_amount:.2f}',
            'total': f'{total:.2f}',
            'estimated_delivery': settings.ESTIMATED_DELIVERY_TIME,
        }

    def clear(self):
        self.session.pop(settings.CART_SESSION_ID, None)
        self.session.pop('coupon_code', None)
        self.cart = {}
        self.save()
