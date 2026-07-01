import requests
import hashlib
from django.conf import settings


def initialize_payment(email, amount, reference, redirect_url=None):
    url = 'https://api.flutterwave.com/v3/payments'
    headers = {
        'Authorization': f'Bearer {settings.FLUTTERWAVE_SECRET_KEY}',
        'Content-Type': 'application/json',
    }
    payload = {
        'tx_ref': reference,
        'amount': str(amount),
        'currency': 'NGN',
        'redirect_url': redirect_url or f'{settings.SITE_URL}/billing/flutterwave/callback/',
        'customer': {
            'email': email,
        },
        'customizations': {
            'title': 'BulkSMS Nigeria - Credit Top-up',
        },
    }
    response = requests.post(url, headers=headers, json=payload)
    return response.json()


def verify_payment(transaction_id):
    url = f'https://api.flutterwave.com/v3/transactions/{transaction_id}/verify'
    headers = {
        'Authorization': f'Bearer {settings.FLUTTERWAVE_SECRET_KEY}',
    }
    response = requests.get(url, headers=headers)
    return response.json()


def verify_webhook(payload, signature):
    computed = hashlib.sha256(
        settings.FLUTTERWAVE_SECRET_KEY.encode('utf-8')
    ).hexdigest()
    return computed == signature
