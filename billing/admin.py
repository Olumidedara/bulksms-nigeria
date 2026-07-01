from django.contrib import admin, messages
from django.utils import timezone
from django.urls import path, reverse
from django.shortcuts import redirect
from django.utils.html import format_html
from django.http import HttpResponseRedirect
from .models import Transaction, BankAccount


@admin.action(description='Approve selected bank transfers')
def approve_transfers(modeladmin, request, queryset):
    count = 0
    for txn in queryset.filter(payment_method='bank_transfer', status='pending'):
        txn.status = Transaction.Status.COMPLETED
        txn.approved_by = request.user
        txn.approved_at = timezone.now()
        txn.save()
        txn.user.wallet.credit(txn.amount)
        count += 1
    messages.success(request, f'{count} transfer(s) approved and wallets credited.')


@admin.action(description='Reject selected bank transfers')
def reject_transfers(modeladmin, request, queryset):
    count = 0
    for txn in queryset.filter(payment_method='bank_transfer', status='pending'):
        txn.status = Transaction.Status.FAILED
        txn.approved_by = request.user
        txn.approved_at = timezone.now()
        txn.save()
        count += 1
    messages.warning(request, f'{count} transfer(s) rejected.')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'payment_method', 'status', 'reference_preview', 'receipt_link', 'action_buttons', 'created_at')
    list_filter = ('payment_method', 'status', 'created_at')
    search_fields = ('user__email', 'reference')
    readonly_fields = ('created_at', 'updated_at')
    actions = [approve_transfers, reject_transfers]
    list_select_related = ('user', 'approved_by')

    def reference_preview(self, obj):
        return obj.reference[:20] + '...' if obj.reference and len(obj.reference) > 20 else obj.reference
    reference_preview.short_description = 'Reference'

    def receipt_link(self, obj):
        if obj.receipt_image:
            return format_html('<a href="{}" target="_blank" style="background:#f3f4f6;padding:2px 8px;border-radius:4px;text-decoration:none;font-size:12px">📷 View Receipt</a>', obj.receipt_image.url)
        return '—'
    receipt_link.short_description = 'Receipt'

    def action_buttons(self, obj):
        if obj.payment_method == 'bank_transfer' and obj.status == 'pending':
            approve_url = reverse('admin:approve_transaction', args=[obj.id])
            reject_url = reverse('admin:reject_transaction', args=[obj.id])
            return format_html(
                '<a href="{}" style="background:#059669;color:white;padding:4px 8px;border-radius:4px;text-decoration:none;font-size:14px;margin-right:4px" title="Approve">✓</a>'
                '<a href="{}" style="background:#dc2626;color:white;padding:4px 8px;border-radius:4px;text-decoration:none;font-size:14px" title="Reject">✗</a>',
                approve_url, reject_url
            )
        return '—'
    action_buttons.short_description = 'Actions'
    action_buttons.allow_tags = True

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:txn_id>/approve/', self.admin_site.admin_view(self.approve_view), name='approve_transaction'),
            path('<int:txn_id>/reject/', self.admin_site.admin_view(self.reject_view), name='reject_transaction'),
        ]
        return custom_urls + urls

    def approve_view(self, request, txn_id):
        txn = Transaction.objects.get(id=txn_id)
        if txn.payment_method == 'bank_transfer' and txn.status == 'pending':
            txn.status = Transaction.Status.COMPLETED
            txn.approved_by = request.user
            txn.approved_at = timezone.now()
            txn.save()
            txn.user.wallet.credit(txn.amount)
            messages.success(request, f'₦{txn.amount} transfer from {txn.user.email} approved!')
        return HttpResponseRedirect(reverse('admin:billing_transaction_changelist'))

    def reject_view(self, request, txn_id):
        txn = Transaction.objects.get(id=txn_id)
        if txn.payment_method == 'bank_transfer' and txn.status == 'pending':
            txn.status = Transaction.Status.FAILED
            txn.approved_by = request.user
            txn.approved_at = timezone.now()
            txn.save()
            messages.warning(request, f'₦{txn.amount} transfer from {txn.user.email} rejected.')
        return HttpResponseRedirect(reverse('admin:billing_transaction_changelist'))


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('bank_name', 'account_name', 'account_number', 'is_active')
    list_editable = ('is_active',)
