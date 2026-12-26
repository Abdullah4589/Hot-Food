from django.urls import path

from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.cart_detail, name='cart_detail'),
    path('add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('api/state/', views.cart_api_state, name='cart_api_state'),
    path('api/add/<int:product_id>/', views.cart_api_add, name='cart_api_add'),
    path('api/update/<int:product_id>/', views.cart_api_update, name='cart_api_update'),
    path('api/remove/<int:product_id>/', views.cart_api_remove, name='cart_api_remove'),
    path('api/coupon/', views.cart_api_coupon, name='cart_api_coupon'),
]
