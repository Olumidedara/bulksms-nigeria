from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    phone = models.CharField(max_length=20, unique=True)
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)

    class Meta:
        db_table = 'accounts_user'

    def __str__(self):
        return self.email or self.username


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accounts_wallet'

    def __str__(self):
        return f"{self.user.email} — ₦{self.balance}"

    SMS_PRICE = Decimal('3.00')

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
