from django import forms

from .models import Order, resolve_coupon


class OrderCreateForm(forms.ModelForm):
    coupon_code = forms.CharField(
        max_length=50,
        required=False,
        label='Promo code',
    )

    class Meta:
        model = Order
        fields = ['first_name', 'last_name', 'email', 'address', 'postal_code', 'city']

    def clean_coupon_code(self):
        raw_code = self.cleaned_data.get('coupon_code', '')
        resolved_code, _, error = resolve_coupon(raw_code)
        if error:
            raise forms.ValidationError(error)
        return resolved_code or ''
