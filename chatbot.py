"""CHATBOT: Claude-powered assistant that knows the live egg stock.

How it works: every time someone asks a question, we (1) read the current stock
from the database, (2) put it into the system prompt, and (3) send the
conversation plus that prompt to the Claude API. So answers always match the
stock the supplier has just set.
"""
import re
from collections import defaultdict

from django.conf import settings

from .models import EggProduct

MODEL = 'claude-sonnet-5-5'
MAX_HISTORY = 20        # only the last N messages are sent to the API (keeps cost down)
MAX_MESSAGE_CHARS = 1000  # cut very long messages

# WhatsApp conversations, kept in memory per phone number: {'whatsapp:+91...': [messages]}
# They are lost when the server restarts (fine for learning; use a database later).
whatsapp_histories = defaultdict(list)


class ChatbotUnavailable(Exception):
    """Raised when the chatbot is not configured (no API key)."""


def stock_summary():
    """Current stock as text. Shows status only, like the public page, not exact quantities."""
    lines = []
    for p in EggProduct.objects.all():
        if not p.in_stock:
            status = 'OUT OF STOCK'
        elif p.low_stock:
            status = 'in stock, running low'
        else:
            status = 'in stock'
        lines.append(f'- {p.name}: Rs {p.price_per_tray} per tray, {status}')
    return '\n'.join(lines) or 'No products are listed yet.'


def system_prompt():
    """The instructions that shape the bot. Edit this text to change its personality or rules."""
    return (
        'You are the helpful assistant for an egg supplier. Keep answers short and clear.\n'
        'Answer questions about the products below: availability, prices and which eggs to '
        'choose. You cannot place orders or promise delivery times; for those, tell the '
        'customer to contact the supplier directly. Only use the stock information below. '
        'If something is not listed, say you do not have that information.\n\n'
        f'Current stock:\n{stock_summary()}'
    )


def clean_history(messages):
    """Validate untrusted chat history from the browser and make it API-ready.

    Anyone can send anything to our chat address, so we keep only well-formed
    {'role': 'user'|'assistant', 'content': text} items."""
    cleaned = []
    for m in messages if isinstance(messages, list) else []:
        if not isinstance(m, dict):
            continue
        role, content = m.get('role'), m.get('content')
        if role in ('user', 'assistant') and isinstance(content, str) and content.strip():
            cleaned.append({'role': role, 'content': content[:MAX_MESSAGE_CHARS]})
    cleaned = cleaned[-MAX_HISTORY:]
    # The API needs the conversation to start with a user message.
    while cleaned and cleaned[0]['role'] != 'user':
        cleaned = cleaned[1:]
    return cleaned


def _status_text(p):
    if not p.in_stock:
        return 'out of stock'
    return 'in stock (running low)' if p.low_stock else 'in stock'


def simple_reply(text, products):
    """NO-API MODE: answer by keyword matching, using the live stock list.

    Works without any API key or internet. It only understands simple questions
    (prices, availability, greetings); the Claude mode understands far more."""
    words = set(re.findall(r'[a-z]+', text.lower()))
    if not products:
        return 'No products are listed yet. Please check back soon.'

    # Which products did the customer mention? Match on the name's distinctive
    # words, e.g. "white" for "White Eggs" ("egg"/"eggs" alone would match everything).
    generic = {'egg', 'eggs', 'tray', 'trays'}
    mentioned = [
        p for p in products
        if any(w in words for w in re.findall(r'[a-z]+', p.name.lower())
               if w not in generic and len(w) > 2)
    ]

    if words & {'order', 'deliver', 'delivery', 'buy', 'book'}:
        return ('I cannot take orders here. Please contact the supplier directly to '
                'place an order or ask about delivery.')

    if mentioned:
        return '\n'.join(
            f'{p.name}: Rs {p.price_per_tray} per tray, {_status_text(p)}.' for p in mentioned
        )

    question_words = {'price', 'prices', 'cost', 'rate', 'rates', 'much', 'stock', 'available',
                      'availability', 'list', 'have', 'what', 'eggs', 'egg', 'sell', 'which'}
    if words & question_words:
        lines = [f'- {p.name}: Rs {p.price_per_tray} per tray, {_status_text(p)}' for p in products]
        return 'Here is what we have right now:\n' + '\n'.join(lines)

    if words & {'hi', 'hello', 'hey', 'namaste'}:
        return 'Hello! Ask me about our eggs, prices or what is in stock.'

    return ('Sorry, I can only answer questions about our eggs, prices and stock. '
            'Try "What eggs do you have?" or "Price of white eggs".')


def ask_claude(history):
    """Return a reply to a conversation.

    With ANTHROPIC_API_KEY set, Claude answers. Without a key we fall back to
    simple_reply() above, so the chatbot works with no API at all.
    Raises anthropic.APIError on API failures when a key is set."""
    # Real Anthropic keys start with "sk-ant-". Anything else (empty, or a leftover
    # placeholder like "your_actual_api_key_here") means: use the no-API mode.
    if not (settings.ANTHROPIC_API_KEY or '').startswith('sk-ant-'):
        history = clean_history(history)
        last_message = history[-1]['content'] if history else ''
        return simple_reply(last_message, list(EggProduct.objects.all()))

    from anthropic import Anthropic  # imported here so the rest of the app works without it

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=MODEL,
        max_tokens=500,               # maximum length of the reply
        system=system_prompt(),       # rules + live stock
        messages=clean_history(history),
    )
    return response.content[0].text
