import requests
from django.conf import settings
from .base import SMSProvider


class SmartSMSProvider(SMSProvider):
    BASE_URL = 'https://app.smartsmssolutions.com/api/v2'

    def __init__(self):
        self.token = settings.SMARTSMS_API_TOKEN

    def send_sms(self, to, message, sender_id=None):
        url = f'{self.BASE_URL}/sms'
        payload = {
            'api_token': self.token,
            'sender_id': sender_id or 'BulkSMS',
            'message': message,
            'recipients': [to] if isinstance(to, str) else to,
        }
        try:
            response = requests.post(url, json=payload, timeout=30)
            data = response.json()
            if data.get('status') == 'success':
                return {
                    'success': True,
                    'provider_message_id': data.get('message_id'),
                    'cost': float(data.get('cost', 0)),
                }
            return {'success': False, 'error': data.get('message', 'Unknown error')}
        except requests.RequestException as e:
            return {'success': False, 'error': str(e)}

    def get_balance(self):
        url = f'{self.BASE_URL}/balance'
        try:
            response = requests.get(url, params={'api_token': self.token}, timeout=10)
            data = response.json()
            return float(data.get('balance', 0))
        except requests.RequestException:
            return 0

    def get_delivery_status(self, message_id):
        url = f'{self.BASE_URL}/delivery-reports'
        try:
            response = requests.get(url, params={'api_token': self.token, 'message_id': message_id}, timeout=10)
            return response.json()
        except requests.RequestException:
            return {'status': 'unknown'}
