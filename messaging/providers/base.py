from abc import ABC, abstractmethod


class SMSProvider(ABC):
    @abstractmethod
    def send_sms(self, to, message, sender_id=None):
        pass

    @abstractmethod
    def get_balance(self):
        pass

    @abstractmethod
    def get_delivery_status(self, message_id):
        pass
