from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models import Transaction


@receiver(post_save, sender=Transaction)
def notify_bank_transfer(sender, instance, created, **kwargs):
    if created and instance.payment_method == Transaction.PaymentMethod.BANK_TRANSFER:
        subject = f"New Bank Transfer Receipt — ₦{instance.amount} from {instance.user.email}"
        message = (
            f"User: {instance.user.email}\n"
            f"Name: {instance.user.get_full_name() or instance.user.username}\n"
            f"Phone: {instance.user.phone}\n"
            f"Amount: ₦{instance.amount}\n"
            f"Reference: {instance.reference}\n"
            f"Date: {instance.created_at}\n"
            f"\nReceipt uploaded. Login to admin to approve/reject.\n"
            f"{settings.SITE_URL}/admin/billing/transaction/{instance.id}/change/"
        )
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [settings.ADMIN_EMAIL],
            fail_silently=True,
        )


@receiver(post_save, sender=Transaction)
def notify_approval(sender, instance, **kwargs):
    if instance.status == Transaction.Status.COMPLETED and instance.approved_by:
        subject = "Your BulkSMS Top-up Has Been Approved!"
        message = (
            f"Hi {instance.user.email},\n\n"
            f"Your bank transfer of ₦{instance.amount} has been approved "
            f"and your wallet has been credited.\n\n"
            f"Reference: {instance.reference}\n"
            f"New Balance: ₦{instance.user.wallet.balance}\n\n"
            f"Thank you for using BulkSMS Nigeria!"
        )
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [instance.user.email],
            fail_silently=True,
        )
