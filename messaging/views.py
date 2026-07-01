from decimal import Decimal
import csv
import io
import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .models import Contact, ContactGroup, SenderID, MessageLog
from .providers.africas_talking import AfricaTalkingProvider


def get_provider():
    return AfricaTalkingProvider()


def normalize_phone(phone):
    phone = re.sub(r'[\s\-\(\)]', '', phone)
    if phone.startswith('0'):
        phone = '234' + phone[1:]
    elif phone.startswith('+'):
        phone = phone[1:]
    elif not phone.startswith('234'):
        phone = '234' + phone
    return phone


@login_required
def send_sms(request):
    groups = ContactGroup.objects.filter(user=request.user)
    sender_ids = SenderID.objects.filter(user=request.user, status=SenderID.Status.APPROVED)

    if request.method == 'POST':
        recipients_raw = request.POST.get('recipients', '')
        group_id = request.POST.get('group')
        message = request.POST.get('message', '').strip()
        sender_id = request.POST.get('sender_id', '')
        schedule = request.POST.get('schedule', '')

        if not message:
            messages.error(request, 'Message cannot be empty.')
            return render(request, 'messaging/send_sms.html', {'groups': groups, 'sender_ids': sender_ids})

        phone_numbers = []
        if group_id:
            group = get_object_or_404(ContactGroup, id=group_id, user=request.user)
            phone_numbers = [normalize_phone(c.phone) for c in group.contacts.all()]
        else:
            phone_numbers = [normalize_phone(p.strip()) for p in recipients_raw.split('\n') if p.strip()]

        if not phone_numbers:
            messages.error(request, 'No recipients provided.')
            return render(request, 'messaging/send_sms.html', {'groups': groups, 'sender_ids': sender_ids})

        wallet = request.user.wallet
        sms_price = wallet.SMS_PRICE
        total_cost = len(phone_numbers) * sms_price

        if wallet.balance < total_cost:
            messages.error(request, f'Insufficient balance. ₦{total_cost} needed, you have ₦{wallet.balance}.')
            return render(request, 'messaging/send_sms.html', {'groups': groups, 'sender_ids': sender_ids})

        provider = get_provider()
        sent_count = 0
        failed_count = 0

        for phone in phone_numbers:
            result = provider.send_sms(phone, message, sender_id or None)
            success = result['success']
            if success:
                wallet.deduct(sms_price)
                sent_count += 1
            else:
                failed_count += 1

            provider_msg_id = result.get('provider_message_id', '')
            if not success:
                provider_msg_id = result.get('error', 'Unknown error')

            MessageLog.objects.create(
                user=request.user,
                recipient=phone,
                message=message,
                sender_id=sender_id,
                status=MessageLog.Status.SENT if success else MessageLog.Status.FAILED,
                provider=provider.__class__.__name__,
                provider_message_id=provider_msg_id,
                cost=sms_price if success else Decimal('0'),
            )

        if sent_count > 0:
            messages.success(request, f'{sent_count}/{len(phone_numbers)} messages sent!')
        if failed_count > 0:
            messages.warning(request, f'{failed_count} messages failed.')

        return redirect('send_sms')

    return render(request, 'messaging/send_sms.html', {'groups': groups, 'sender_ids': sender_ids})


@login_required
def contacts(request):
    contact_list = Contact.objects.filter(user=request.user).select_related('group')
    groups = ContactGroup.objects.filter(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_contact':
            name = request.POST.get('name', '')
            phone = request.POST.get('phone', '')
            group_id = request.POST.get('group')
            if phone:
                Contact.objects.create(
                    user=request.user,
                    name=name,
                    phone=phone,
                    group_id=group_id or None,
                )
                messages.success(request, 'Contact added!')

        elif action == 'add_group':
            group_name = request.POST.get('group_name', '')
            if group_name:
                ContactGroup.objects.create(user=request.user, name=group_name)
                messages.success(request, f'Group "{group_name}" created!')

        elif action == 'import_csv':
            csv_file = request.FILES.get('csv_file')
            if csv_file:
                decoded = csv_file.read().decode('utf-8')
                reader = csv.DictReader(io.StringIO(decoded))
                count = 0
                for row in reader:
                    name = row.get('name', row.get('Name', ''))
                    phone = row.get('phone', row.get('Phone', ''))
                    if phone:
                        Contact.objects.get_or_create(
                            user=request.user,
                            phone=phone,
                            defaults={'name': name},
                        )
                        count += 1
                messages.success(request, f'{count} contacts imported!')

        return redirect('contacts')

    context = {
        'contacts': contact_list,
        'groups': groups,
        'sender_ids': SenderID.objects.filter(user=request.user),
    }
    return render(request, 'messaging/contacts.html', context)


@login_required
def delete_contact(request, contact_id):
    contact = get_object_or_404(Contact, id=contact_id, user=request.user)
    contact.delete()
    messages.success(request, 'Contact deleted.')
    return redirect('contacts')


@login_required
def message_history(request):
    logs = MessageLog.objects.filter(user=request.user)[:100]
    return render(request, 'messaging/history.html', {'logs': logs})


@login_required
def request_sender_id(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if name and len(name) <= 11:
            SenderID.objects.get_or_create(user=request.user, name=name)
            messages.success(request, f'Sender ID "{name}" submitted for approval.')
        else:
            messages.error(request, 'Sender ID must be 11 characters or less.')
        return redirect('contacts')
    return redirect('contacts')
