import uuid
import json
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .models import Transaction, BankAccount
from . import paystack, flutterwave


@login_required
def buy_credits(request):
    bank_accounts = BankAccount.objects.filter(is_active=True)
    context = {
        'paystack_public_key': settings.PAYSTACK_PUBLIC_KEY,
        'flutterwave_public_key': settings.FLUTTERWAVE_PUBLIC_KEY,
        'bank_accounts': bank_accounts,
        'minimum_topup': settings.MINIMUM_TOPUP,
        'price_per_unit': settings.SMS_PRICE_PER_UNIT,
    }
    return render(request, 'billing/buy_credits.html', context)


@login_required
def paystack_initialize(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    import json
    data = json.loads(request.body)
    amount = float(data.get('amount', 0))

    if amount < settings.MINIMUM_TOPUP:
        return JsonResponse({'error': f'Minimum top-up is ₦{settings.MINIMUM_TOPUP}'}, status=400)

    reference = f'PS-{uuid.uuid4().hex[:12].upper()}'
    txn = Transaction.objects.create(
        user=request.user,
        amount=amount,
        payment_method=Transaction.PaymentMethod.PAYSTACK,
        reference=reference,
    )

    result = paystack.initialize_payment(
        email=request.user.email,
        amount=amount,
        reference=reference,
    )

    if result.get('status'):
        return JsonResponse({
            'authorization_url': result['data']['authorization_url'],
            'reference': reference,
        })
    else:
        txn.status = Transaction.Status.FAILED
        txn.save()
        return JsonResponse({'error': result.get('message', 'Payment initialization failed')}, status=400)


@login_required
def paystack_callback(request):
    reference = request.GET.get('reference')
    if not reference:
        messages.error(request, 'No payment reference found.')
        return redirect('buy_credits')

    try:
        txn = Transaction.objects.get(reference=reference)
    except Transaction.DoesNotExist:
        messages.error(request, 'Transaction not found.')
        return redirect('buy_credits')

    result = paystack.verify_payment(reference)
    if result.get('status') and result['data']['status'] == 'success':
        txn.status = Transaction.Status.COMPLETED
        txn.save()
        txn.user.wallet.credit(txn.amount)
        messages.success(request, f'₦{txn.amount} credited to your wallet!')
    else:
        txn.status = Transaction.Status.FAILED
        txn.save()
        messages.error(request, 'Payment verification failed.')

    return redirect('dashboard')


@csrf_exempt
@require_POST
def paystack_webhook(request):
    payload = request.body
    signature = request.META.get('HTTP_X_PAYSTACK_SIGNATURE', '')

    if not paystack.verify_webhook(payload, signature):
        return HttpResponse(status=400)

    event = json.loads(payload)
    if event['event'] == 'charge.success':
        reference = event['data']['reference']
        try:
            txn = Transaction.objects.get(reference=reference, status=Transaction.Status.PENDING)
            txn.status = Transaction.Status.COMPLETED
            txn.save()
            txn.user.wallet.credit(txn.amount)
        except Transaction.DoesNotExist:
            pass

    return HttpResponse(status=200)


@login_required
def flutterwave_initialize(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    import json
    data = json.loads(request.body)
    amount = float(data.get('amount', 0))

    if amount < settings.MINIMUM_TOPUP:
        return JsonResponse({'error': f'Minimum top-up is ₦{settings.MINIMUM_TOPUP}'}, status=400)

    reference = f'FW-{uuid.uuid4().hex[:12].upper()}'
    txn = Transaction.objects.create(
        user=request.user,
        amount=amount,
        payment_method=Transaction.PaymentMethod.FLUTTERWAVE,
        reference=reference,
    )

    result = flutterwave.initialize_payment(
        email=request.user.email,
        amount=amount,
        reference=reference,
    )

    if result.get('status') == 'success':
        return JsonResponse({
            'authorization_url': result['data']['link'],
            'reference': reference,
        })
    else:
        txn.status = Transaction.Status.FAILED
        txn.save()
        return JsonResponse({'error': result.get('message', 'Payment initialization failed')}, status=400)


@login_required
def flutterwave_callback(request):
    status = request.GET.get('status')
    tx_ref = request.GET.get('tx_ref')
    transaction_id = request.GET.get('transaction_id')

    if not tx_ref or status != 'successful':
        messages.error(request, 'Payment was not successful.')
        return redirect('buy_credits')

    try:
        txn = Transaction.objects.get(reference=tx_ref)
    except Transaction.DoesNotExist:
        messages.error(request, 'Transaction not found.')
        return redirect('buy_credits')

    if transaction_id:
        result = flutterwave.verify_payment(transaction_id)
        if result.get('status') == 'success' and result['data']['status'] == 'successful':
            txn.status = Transaction.Status.COMPLETED
            txn.save()
            txn.user.wallet.credit(txn.amount)
            messages.success(request, f'₦{txn.amount} credited to your wallet!')
        else:
            txn.status = Transaction.Status.FAILED
            txn.save()
            messages.error(request, 'Payment verification failed.')
    else:
        txn.status = Transaction.Status.COMPLETED
        txn.save()
        txn.user.wallet.credit(txn.amount)
        messages.success(request, f'₦{txn.amount} credited to your wallet!')

    return redirect('dashboard')


@csrf_exempt
@require_POST
def flutterwave_webhook(request):
    payload = json.loads(request.body)
    signature = request.META.get('verif-hash', '')

    if not flutterwave.verify_webhook(payload, signature):
        return HttpResponse(status=400)

    if payload.get('event') == 'charge.completed' and payload['data']['status'] == 'successful':
        tx_ref = payload['data']['tx_ref']
        try:
            txn = Transaction.objects.get(reference=tx_ref, status=Transaction.Status.PENDING)
            txn.status = Transaction.Status.COMPLETED
            txn.save()
            txn.user.wallet.credit(txn.amount)
        except Transaction.DoesNotExist:
            pass

    return HttpResponse(status=200)


@login_required
def bank_transfer_confirm(request):
    if request.method != 'POST':
        return redirect('buy_credits')

    amount = float(request.POST.get('amount', 0))
    receipt = request.FILES.get('receipt')

    if amount < settings.MINIMUM_TOPUP:
        messages.error(request, f'Minimum top-up is ₦{settings.MINIMUM_TOPUP}')
        return redirect('buy_credits')

    if not receipt:
        messages.error(request, 'Please upload a payment receipt.')
        return redirect('buy_credits')

    reference = f'BT-{uuid.uuid4().hex[:12].upper()}'
    Transaction.objects.create(
        user=request.user,
        amount=amount,
        payment_method=Transaction.PaymentMethod.BANK_TRANSFER,
        reference=reference,
        receipt_image=receipt,
    )

    messages.success(request, 'Receipt submitted! The admin will approve your payment shortly.')
    return redirect('dashboard')
