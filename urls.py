"""URLS: map a web address to the view function that handles it.

path('<address>', <view function>, name='<nickname>')
The nickname lets templates write {% url 'dashboard' %} instead of hard-coding addresses.
"""
from django.urls import path
from . import views

urlpatterns = [
    # --- Stock pages ---
    path('', views.public_list, name='public_list'),                    # customers (read-only)
    path('dashboard/', views.dashboard, name='dashboard'),              # supplier (login needed)
    path('add/', views.add_product, name='add_product'),
    path('edit/<int:pk>/', views.edit_product, name='edit_product'),    # <int:pk> = product id
    path('update/<int:pk>/', views.update_stock, name='update_stock'),  # quick quantity change
    path('delete/<int:pk>/', views.delete_product, name='delete_product'),

    # --- Chatbot ---
    path('chat/', views.chat_page, name='chat'),                        # the chat web page
    path('chat/api/', views.chat_api, name='chat_api'),                 # page's JavaScript calls this

    # --- WhatsApp ---
    path('whatsapp/', views.whatsapp_webhook, name='whatsapp_webhook'),  # Twilio calls this
]
