from django.urls import path
from . import views

urlpatterns = [
    path('buy/', views.buy_credits, name='buy_credits'),
    path('paystack/initialize/', views.paystack_initialize, name='paystack_initialize'),
    path('paystack/callback/', views.paystack_callback, name='paystack_callback'),
    path('paystack/webhook/', views.paystack_webhook, name='paystack_webhook'),
    path('flutterwave/initialize/', views.flutterwave_initialize, name='flutterwave_initialize'),
    path('flutterwave/callback/', views.flutterwave_callback, name='flutterwave_callback'),
    path('flutterwave/webhook/', views.flutterwave_webhook, name='flutterwave_webhook'),
    path('bank-transfer/confirm/', views.bank_transfer_confirm, name='bank_transfer_confirm'),
]
