import requests
import json
import hmac
import hashlib
from django.conf import settings
from django.urls import reverse


def initialize_payment(email, amount, reference, callback_url=None):
    url = 'https://api.paystack.co/transaction/initialize'
    headers = {
        'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
        'Content-Type': 'application/json',
    }
    payload = {
        'email': email,
        'amount': int(amount * 100),
        'reference': reference,
        'callback_url': callback_url or f'{settings.SITE_URL}/billing/paystack/callback/',
    }
    response = requests.post(url, headers=headers, json=payload)
    return response.json()


def verify_payment(reference):
    url = f'https://api.paystack.co/transaction/verify/{reference}'
    headers = {
        'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
    }
    response = requests.get(url, headers=headers)
    return response.json()


def verify_webhook(payload, signature):
    computed = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode('utf-8'),
        payload,
        hashlib.sha512
    ).hexdigest()
    return hmac.compare_digest(computed, signature)
