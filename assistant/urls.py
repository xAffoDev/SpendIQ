from django.urls import path
from . import views

urlpatterns = [
    path('history/', views.chat_history, name='chat-history'),
    path('send/', views.chat_send, name='chat-send'),
    path('clear/', views.clear_chat, name='chat-clear'),
]
