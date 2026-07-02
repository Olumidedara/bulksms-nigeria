from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings


class User(AbstractUser):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, default='')
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def __str__(self):
        return self.email


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accounts_wallet'

    def __str__(self):
        return f"{self.user.email} — ₦{self.balance}"

    @property
    def SMS_PRICE(self):
        return Decimal(str(getattr(settings, 'SMS_PRICE_PER_UNIT', '6.99')))

    def has_sufficient_credits(self, unit_count):
        cost = Decimal(unit_count) * self.SMS_PRICE
        return self.balance >= cost

    def deduct(self, amount):
        amount = Decimal(amount)
        if self.balance >= amount:
            self.balance -= amount
            self.save()
            return True
        return False

    def credit(self, amount):
        self.balance += Decimal(amount)
        self.save()
