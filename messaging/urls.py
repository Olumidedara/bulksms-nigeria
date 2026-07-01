from django.urls import path
from . import views

urlpatterns = [
    path('send/', views.send_sms, name='send_sms'),
    path('contacts/', views.contacts, name='contacts'),
    path('contacts/<int:contact_id>/delete/', views.delete_contact, name='delete_contact'),
    path('history/', views.message_history, name='message_history'),
    path('sender-id/request/', views.request_sender_id, name='request_sender_id'),
]
