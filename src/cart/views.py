import json
import re

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from myapp.models import Product

from .cart import Cart, MAX_ITEM_QUANTITY
from .forms import CartAddProductForm

_INT_RE = re.compile(r'^-?\d+$')


def _wants_json(request):
    accept = request.headers.get('Accept', '')
    xrw = request.headers.get('X-Requested-With', '')
    return xrw == 'XMLHttpRequest' or 'application/json' in accept


def _parse_payload(request):
    content_type = (request.content_type or '').lower()
    if 'application/json' in content_type:
        if not request.body:
            return {}, None
        try:
            data = json.loads(request.body.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return None, JsonResponse({'error': 'Invalid JSON payload.'}, status=400)
        if not isinstance(data, dict):
            return None, JsonResponse({'error': 'Invalid JSON payload.'}, status=400)
        return data, None
    return request.POST, None


def _parse_strict_int(value):
    if isinstance(value, (bool, float)) or value is None:
        raise ValueError('Not a strict integer')
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not _INT_RE.match(stripped):
            raise ValueError('Not a strict integer string')
        return int(stripped)
    raise ValueError('Unsupported integer type')


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, available=True)
    form = CartAddProductForm(request.POST)
    if form.is_valid():
        cd = form.cleaned_data
        cart.add(
            product=product,
            quantity=cd['quantity'],
            update_quantity=cd['update'],
        )
        if _wants_json(request):
            return JsonResponse(cart.to_dict())
    elif _wants_json(request):
        return JsonResponse(
            {'error': 'Invalid quantity.', 'errors': form.errors},
            status=400,
        )
    return redirect('cart:cart_detail')


def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    if _wants_json(request):
        return JsonResponse(cart.to_dict())
    return redirect('cart:cart_detail')


def cart_detail(request):
    cart = Cart(request)
    for item in cart:
        item['update_quantity_form'] = CartAddProductForm(
            initial={'quantity': item['quantity'], 'update': True}
        )
    return render(request, 'cart/detail.html', {'cart': cart})


@require_GET
def cart_api_state(request):
    cart = Cart(request)
    return JsonResponse(cart.to_dict())


@require_POST
def cart_api_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, available=True)
    payload, error_resp = _parse_payload(request)
    if error_resp:
        return error_resp

    raw_quantity = payload['quantity'] if 'quantity' in payload else 1
    try:
        quantity = _parse_strict_int(raw_quantity)
    except ValueError:
        return JsonResponse(
            {'error': 'Quantity must be an integer between 1 and 20.'},
            status=400,
        )
    if quantity <= 0 or quantity > MAX_ITEM_QUANTITY:
        return JsonResponse(
            {'error': f'Quantity must be an integer between 1 and {MAX_ITEM_QUANTITY}.'},
            status=400,
        )

    raw_update = payload.get('update', False)
    if isinstance(raw_update, bool):
        update = raw_update
    elif isinstance(raw_update, str):
        update = raw_update.strip().lower() in {'1', 'true', 'yes', 'on'}
    else:
        update = bool(raw_update)

    cart = Cart(request)
    if not update:
        current_qty = cart.cart.get(str(product.id), {}).get('quantity', 0)
        if current_qty + quantity > MAX_ITEM_QUANTITY:
            return JsonResponse(
                {'error': f'Quantity cannot exceed {MAX_ITEM_QUANTITY}.'},
                status=400,
            )

    cart.add(product=product, quantity=quantity, update_quantity=update)
    return JsonResponse(cart.to_dict())


@require_POST
def cart_api_update(request, product_id):
    product = get_object_or_404(Product, id=product_id, available=True)
    payload, error_resp = _parse_payload(request)
    if error_resp:
        return error_resp

    has_quantity = 'quantity' in payload
    has_delta = 'delta' in payload
    if not has_quantity and not has_delta:
        return JsonResponse(
            {'error': 'Provide either quantity or delta.'},
            status=400,
        )

    cart = Cart(request)
    try:
        if has_quantity:
            target = _parse_strict_int(payload['quantity'])
        else:
            delta = _parse_strict_int(payload['delta'])
            current_qty = cart.cart.get(str(product.id), {}).get('quantity', 0)
            target = current_qty + delta
    except ValueError:
        return JsonResponse(
            {'error': 'Quantity or delta must be a valid integer.'},
            status=400,
        )

    if target > MAX_ITEM_QUANTITY:
        return JsonResponse(
            {'error': f'Quantity cannot exceed {MAX_ITEM_QUANTITY}.'},
            status=400,
        )

    if target <= 0:
        cart.remove(product)
    else:
        cart.add(product=product, quantity=target, update_quantity=True)

    return JsonResponse(cart.to_dict())


@require_POST
def cart_api_remove(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = Cart(request)
    cart.remove(product)
    return JsonResponse(cart.to_dict())


@require_POST
def cart_api_coupon(request):
    payload, error_resp = _parse_payload(request)
    if error_resp:
        return error_resp

    code = payload.get('code', '')
    if not isinstance(code, str):
        return JsonResponse({'error': 'Promo code must be a string.'}, status=400)

    cart = Cart(request)
    ok, error = cart.set_coupon(code)
    if not ok:
        data = cart.to_dict()
        data['error'] = error
        return JsonResponse(data, status=400)
    return JsonResponse(cart.to_dict())
