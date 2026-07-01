import urllib3
import requests
from django.conf import settings
from .base import SMSProvider

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class AfricaTalkingProvider(SMSProvider):
    def __init__(self):
        self.api_key = settings.AT_API_KEY
        self.username = settings.AT_USERNAME

    def _headers(self):
        return {
            'Accept': 'application/json',
            'apiKey': self.api_key,
        }

    def send_sms(self, to, message, sender_id=None):
        is_sandbox = self.username == 'sandbox'
        if is_sandbox:
            url = 'https://api.sandbox.africastalking.com/version1/messaging'
            payload = {
                'username': self.username,
                'to': to if isinstance(to, str) else ','.join(to),
                'message': message,
            }
        else:
            url = 'https://api.africastalking.com/version1/messaging/bulk'
            payload = {
                'username': self.username,
                'phoneNumbers': to if isinstance(to, list) else [to],
                'message': message,
                'enqueue': True,
            }
            if sender_id:
                payload['from'] = sender_id

        try:
            kwargs = {'headers': self._headers(), 'timeout': 30}
            if is_sandbox:
                kwargs['data'] = payload
                kwargs['verify'] = False
            else:
                kwargs['headers']['Content-Type'] = 'application/json'
                kwargs['json'] = payload
            response = requests.post(url, **kwargs)
            try:
                data = response.json()
            except ValueError:
                return {'success': False, 'error': f'API returned non-JSON: HTTP {response.status_code} - {response.text[:200]}'}
            entries = data.get('SMSMessageData', {}).get('Recipients', [])
            if entries:
                entry = entries[0]
                status = entry.get('status', '')
                return {
                    'success': status == 'Success',
                    'provider_message_id': entry.get('messageId'),
                    'error': entry.get('description', entry.get('status', 'Unknown')) if status != 'Success' else '',
                    'cost': float(entry.get('cost', '0').replace('NGN ', '')),
                }
            msg = data.get('SMSMessageData', {}).get('Message', 'Unknown')
            return {'success': False, 'error': msg}
        except requests.RequestException as e:
            return {'success': False, 'error': str(e)}
        except (KeyError, TypeError) as e:
            return {'success': False, 'error': f'Parse error: {e}'}

    def get_balance(self):
        is_sandbox = self.username == 'sandbox'
        url = f'{"http" if is_sandbox else "https"}://api.{"sandbox." if is_sandbox else ""}africastalking.com/version1/user'
        try:
            kwargs = {'headers': self._headers(), 'params': {'username': self.username}, 'timeout': 10}
            if is_sandbox:
                kwargs['verify'] = False
            response = requests.get(url, **kwargs)
            data = response.json()
            balance = data.get('UserData', {}).get('balance', '0')
            return float(balance.replace('NGN ', ''))
        except requests.RequestException:
            return 0

    def get_delivery_status(self, message_id):
        return {'status': 'unknown'}
