from django.contrib import admin
from .models import SenderID, ContactGroup, Contact, MessageLog


@admin.register(SenderID)
class SenderIDAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'user__email')
    actions = ['approve_sender_ids', 'reject_sender_ids']

    @admin.action(description='Approve selected sender IDs')
    def approve_sender_ids(modeladmin, request, queryset):
        queryset.update(status=SenderID.Status.APPROVED)

    @admin.action(description='Reject selected sender IDs')
    def reject_sender_ids(modeladmin, request, queryset):
        queryset.update(status=SenderID.Status.REJECTED)


@admin.register(ContactGroup)
class ContactGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    search_fields = ('name', 'user__email')


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'user', 'group', 'created_at')
    list_filter = ('group',)
    search_fields = ('name', 'phone', 'user__email')


@admin.register(MessageLog)
class MessageLogAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'user', 'status', 'provider', 'cost', 'created_at')
    list_filter = ('status', 'provider', 'created_at')
    search_fields = ('recipient', 'user__email')
    readonly_fields = ('created_at',)
