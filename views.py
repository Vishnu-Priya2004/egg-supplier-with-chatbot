"""VIEWS: a view receives a web request and returns a response (a page, JSON, ...).

Sections: 1) stock pages  2) web chatbot  3) WhatsApp chatbot (Twilio webhook)
"""
import json
import logging

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import chatbot
from .forms import EggProductForm
from .models import EggProduct

logger = logging.getLogger(__name__)

WHATSAPP_MAX_CHARS = 1500  # WhatsApp messages via Twilio are limited to 1600


# ======================= 1) STOCK PAGES =======================

def public_list(request):
    """Customers see this: read-only stock status. No login needed."""
    return render(request, 'eggs/public_list.html',
                  {'products': EggProduct.objects.all()})


@login_required  # visitors who are not logged in are sent to the login page
def dashboard(request):
    """Supplier sees this: manage stock."""
    products = EggProduct.objects.all()
    context = {
        'products': products,
        'out_count': sum(1 for p in products if not p.in_stock),   # how many are out
        'low_count': sum(1 for p in products if p.low_stock),      # how many are low
    }
    return render(request, 'eggs/dashboard.html', context)


@login_required
def add_product(request):
    # request.POST is empty on a normal visit (shows a blank form) and filled when submitted.
    form = EggProductForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('dashboard')
    return render(request, 'eggs/form.html', {'form': form, 'title': 'Add Product'})


@login_required
def edit_product(request, pk):
    product = get_object_or_404(EggProduct, pk=pk)  # 404 page if the id does not exist
    form = EggProductForm(request.POST or None, instance=product)  # instance = edit, not add
    if form.is_valid():
        form.save()  # saving triggers the WhatsApp alert signal if the status changed
        return redirect('dashboard')
    return render(request, 'eggs/form.html', {'form': form, 'title': 'Edit Product'})


@login_required
def update_stock(request, pk):
    """The quick 'Save' box next to each row on the dashboard."""
    product = get_object_or_404(EggProduct, pk=pk)
    if request.method == 'POST':
        try:
            product.quantity = max(0, int(request.POST.get('quantity', 0)))  # never negative
            product.save()
        except ValueError:
            pass  # ignore non-numeric input
    return redirect('dashboard')


@login_required
def delete_product(request, pk):
    product = get_object_or_404(EggProduct, pk=pk)
    if request.method == 'POST':  # only delete on a POST, never from just opening a link
        product.delete()
    return redirect('dashboard')


# ======================= 2) WEB CHATBOT =======================

def chat_page(request):
    """The HTML page. Its JavaScript sends messages to chat_api below."""
    return render(request, 'eggs/chat.html')


def _rate_limited(request, limit=30, window=3600):
    """Basic per-IP limit (30 messages per hour) so a stranger cannot burn your API credit."""
    key = f"chat-rate:{request.META.get('REMOTE_ADDR', '?')}"
    if cache.add(key, 1, window):  # first message from this IP: start a counter
        return False
    try:
        return cache.incr(key) > limit
    except ValueError:  # the counter expired between the two calls: start again
        cache.set(key, 1, window)
        return False


@require_POST  # only accept POST requests
def chat_api(request):
    """Receives the conversation as JSON, returns Claude's reply as JSON."""
    if _rate_limited(request):
        return JsonResponse({'error': 'Too many messages. Please try again later.'}, status=429)

    try:
        data = json.loads(request.body)
    except ValueError:
        data = {}
    # The data comes from the internet, so clean it before using it.
    history = chatbot.clean_history(data.get('messages') if isinstance(data, dict) else None)
    if not history:
        return JsonResponse({'error': 'No messages received.'}, status=400)

    try:
        return JsonResponse({'reply': chatbot.ask_claude(history)})
    except chatbot.ChatbotUnavailable as exc:  # no API key configured
        return JsonResponse({'error': str(exc)}, status=503)
    except Exception:
        # Details go to your terminal; the visitor gets a friendly message.
        logger.exception('Chatbot request failed')
        return JsonResponse(
            {'error': 'The chatbot could not answer right now. Check the terminal for details.'},
            status=502,
        )


# ======================= 3) WHATSAPP CHATBOT =======================
# Flow: customer messages the Twilio number -> Twilio POSTs to /whatsapp/ ->
# we ask Claude -> we reply in TwiML (Twilio's XML format) -> Twilio sends it on WhatsApp.

def _twiml(text):
    """Wrap text in the XML reply format Twilio expects."""
    from twilio.twiml.messaging_response import MessagingResponse

    resp = MessagingResponse()
    resp.message(text[:WHATSAPP_MAX_CHARS])
    return HttpResponse(str(resp), content_type='application/xml')


def _from_twilio(request):
    """Check Twilio's signature so strangers cannot use your webhook (and your API credit).
    Twilio signs each request using your Auth Token and the exact public URL it called."""
    from twilio.request_validator import RequestValidator

    token = settings.TWILIO_AUTH_TOKEN
    if not token:
        return False  # cannot verify, so refuse
    base = settings.PUBLIC_URL.rstrip('/')  # your ngrok address from .env
    url = f'{base}{request.path}' if base else request.build_absolute_uri()
    signature = request.headers.get('X-Twilio-Signature', '')
    return RequestValidator(token).validate(url, request.POST.dict(), signature)


@csrf_exempt  # Twilio is not a browser and cannot send a CSRF token; the signature check replaces it
@require_POST
def whatsapp_webhook(request):
    if not _from_twilio(request):
        return HttpResponseForbidden('Forbidden')

    sender = request.POST.get('From', '')        # e.g. 'whatsapp:+919876543210'
    text = request.POST.get('Body', '').strip()  # the message text
    if not sender or not text:
        return _twiml('Please send a text message.')

    history = chatbot.whatsapp_histories[sender]  # this person's own conversation
    if text.lower() in ('reset', '/reset', 'clear'):
        history.clear()
        return _twiml('Conversation cleared. How can I help?')

    history.append({'role': 'user', 'content': text})
    try:
        reply = chatbot.ask_claude(history)
    except Exception:
        logger.exception('WhatsApp chatbot failed')
        history.pop()  # do not keep a message that got no answer
        return _twiml('Sorry, I could not answer just now. Please try again.')

    history.append({'role': 'assistant', 'content': reply})
    del history[:-chatbot.MAX_HISTORY]  # keep only the most recent messages
    return _twiml(reply)
