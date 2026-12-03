# WhatsApp setup (Twilio sandbox)

Two features, both using one Twilio account:

- **Part A: stock alerts.** When a product newly becomes low or out of stock, the supplier gets a WhatsApp message, for example `LOW STOCK: White Eggs has only 5 tray(s) left (alert level: 10).` Alerts fire only when the status *changes* (50 -> 5, or 5 -> 0), and work from the dashboard, edit form and Django admin. If WhatsApp is not set up the app keeps working.
- **Part B: WhatsApp chatbot.** Customers (or you) message the sandbox number and the same chatbot as `/chat/` replies, knowing the live stock. Send `reset` to clear a conversation.

Do Part A first. Part B also needs ngrok.

## Part A: stock alerts

### 1. Join the Twilio sandbox
1. Sign up at https://www.twilio.com and open the Console.
2. Go to **Messaging > Try it out > Send a WhatsApp message**.
3. From **your WhatsApp**, send `join <your-sandbox-code>` to the sandbox number (+1 415 523 8886). The Console shows your exact code and a QR code.
4. Copy your **Account SID** and **Auth Token** from the Console home page.

### 2. Fill in `.env`
Copy `.env.example` to `.env` (next to `manage.py`) and set:
```
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
SUPPLIER_WHATSAPP_TO=whatsapp:+91XXXXXXXXXX
```
Use your own number with the country code, no spaces.

### 3. Test
```powershell
python manage.py test_whatsapp
```
You should see "Sent. Check your WhatsApp." Then on the dashboard set a product to 5 (LOW STOCK message), then to 0 (OUT OF STOCK message).

## Part B: WhatsApp chatbot

Flow: you message the sandbox number, Twilio calls your app's `/whatsapp/` address, the app asks Claude, and the reply goes back to your WhatsApp. Twilio cannot reach `localhost`, so ngrok gives your local app a public address.

1. Make sure `ANTHROPIC_API_KEY` and `TWILIO_AUTH_TOKEN` are set in `.env`, and `python manage.py runserver` is running.
2. Install ngrok from https://ngrok.com/download, create a free account, and run the one-time command from its dashboard: `ngrok config add-authtoken <token>`
3. In a second terminal run:
   ```powershell
   ngrok http 8000
   ```
   Copy the `https://....ngrok-free.app` address it shows.
4. Put that address in `.env` as `PUBLIC_URL` (no trailing slash), then **stop and restart `runserver`**.
5. In the Twilio Console open **Messaging > Try it out > Send a WhatsApp message > Sandbox settings**. In **When a message comes in** enter `https://<your-ngrok-address>/whatsapp/` (keep the trailing slash), method **POST**, then Save.
6. Send "Are white eggs in stock?" from your WhatsApp to the sandbox number.

## Sandbox limits
- **The join expires after 3 days.** Send `join <code>` again when messages stop.
- **24-hour window.** Free-form messages to you work only within 24 hours of your last message to the sandbox number. If an alert does not arrive, send "hi" to the sandbox number and try again. Replies in Part B are always inside this window.
- **The ngrok address changes** each time you restart ngrok on the free plan: update `PUBLIC_URL` and the Twilio webhook, then restart `runserver`.
- The sandbox is for testing only, trial accounts include a limited number of WhatsApp messages, and only phones that joined the sandbox can chat with it.
- **Going live:** messaging at any time, or messaging customers, needs your own WhatsApp Business sender and approved message templates in Twilio. That needs business verification, so test with the sandbox first.
- Security: the webhook checks Twilio's signature on every request and rejects anything else, so strangers cannot use your Anthropic credit through it.
- WhatsApp conversations are kept in memory and reset when the server restarts. Replies are capped at 1,500 characters.

## Troubleshooting
| Problem | Fix |
|---|---|
| `WhatsApp is not configured` | `.env` missing, misnamed, or not next to `manage.py`. Restart `runserver` after editing |
| Error 63015 | Your phone has not joined the sandbox, or the join expired. Send `join <code>` again |
| 401 / `Authenticate` error | Wrong Account SID or Auth Token |
| Alert test works but no alert on save | Status did not change (50 -> 40), or the product is new. Alerts fire only when it newly becomes low or out |
| No chatbot reply on WhatsApp | Check the `runserver` terminal and Twilio Console > Monitor > Logs > Errors |
| Terminal shows 403 on `/whatsapp/` | `PUBLIC_URL` is stale or wrong, or the Auth Token is wrong. It must match the current ngrok address, and you must restart `runserver` |
| Twilio error 11200 | Twilio could not reach the webhook: is ngrok running, and does the Twilio URL end in `/whatsapp/`? |
| Browser or Twilio shows `DisallowedHost` | Your tunnel domain is not in `ALLOWED_HOSTS` in `config/settings.py`; add it |
