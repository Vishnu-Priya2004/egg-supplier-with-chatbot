# Egg Supplier App (stock + chatbot + WhatsApp)

One Django project with everything in it:

| Feature | Where |
|---|---|
| Customers see In Stock / Out of Stock | `/` |
| Supplier logs in and manages stock | `/accounts/login/` then `/dashboard/` |
| Chatbot that knows the live stock (Claude API) | `/chat/` |
| WhatsApp alert to the supplier when an item goes low or out of stock | automatic, see WHATSAPP.md |
| Same chatbot answering customers on WhatsApp | `/whatsapp/` webhook, see WHATSAPP.md |

The stock pages work on their own. The chatbot needs an Anthropic API key, and WhatsApp needs a Twilio account. Set those up later if you want.

## 1. Install the tools
Python 3.10+ (tick "Add Python to PATH"), VS Code and Git.

## 2. Open the project in VS Code
1. Unzip `egg-supplier.zip`, then **File > Open Folder** and choose the folder that contains `manage.py`.
2. VS Code suggests some extensions (Python, Pylance, Django, SQLite Viewer). Click **Install**.
3. Open the terminal with `` Ctrl+` ``.

## 3. Create the virtual environment and install packages
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
The line must start with `(venv)`. Then press `Ctrl+Shift+P`, choose **Python: Select Interpreter**, and pick the one inside `venv`.

## 4. Create the database and your login
```powershell
python manage.py makemigrations eggs
python manage.py migrate
python manage.py createsuperuser
```

## 5. Run it
```powershell
python manage.py runserver
```
Open **http://127.0.0.1:8000/**. Stop with `Ctrl+C`.

Log in at `/accounts/login/`, open the dashboard and add a product, for example White Eggs, price 180, quantity 50.

## 6. The chatbot
**No API key needed to start.** If `ANTHROPIC_API_KEY` is empty or missing, the chatbot automatically uses a built-in keyword mode that answers from your live stock: "What eggs do you have?", "Price of white eggs", "Are brown eggs in stock?". It cannot hold a free-form conversation, but it works offline, costs nothing, and also powers the WhatsApp chatbot.

To get the smarter Claude-powered version, add a key:
1. Get an API key at https://console.anthropic.com (add credit if asked).
2. Copy `.env.example` to a new file named `.env` (same folder as `manage.py`).
3. Set `ANTHROPIC_API_KEY=sk-ant-...` (no quotes, no spaces).
4. Restart `runserver` and open http://127.0.0.1:8000/chat/ and ask "Are white eggs in stock?"

The bot answers from your live stock list. It shows status only (in stock, running low, out of stock), the same as the public page, not exact quantities. It also limits each visitor to 30 messages an hour so strangers cannot use up your API credit. To change its personality or rules, edit `system_prompt()` in `eggs/chatbot.py`.

## 7. Turn on WhatsApp
Follow **WHATSAPP.md**: first the stock alerts (about 10 minutes), then optionally the WhatsApp chatbot (needs ngrok).

## 8. Debug in VS Code
Press `F5` and choose **Python Debugger: Django**. Click left of a line number to set a breakpoint, then load the page.

## 9. Test checklist
1. Add "White Eggs", quantity 50: shows **In Stock**.
2. Change quantity to 5: **Low Stock**, and a WhatsApp alert if configured.
3. Change quantity to 0: **Out of Stock**, and a second WhatsApp alert.
4. Ask the chatbot about white eggs: it now says they are out of stock.
5. Open the public page in a private window: customers cannot edit anything.

## 10. Project structure
```
egg-supplier/
├── manage.py
├── requirements.txt
├── .env.example        copy to .env and fill in
├── WHATSAPP.md
├── config/             settings.py, urls.py
└── eggs/
    ├── models.py       EggProduct (quantity -> in_stock / low_stock)
    ├── views.py        stock pages, chat page + API, WhatsApp webhook
    ├── chatbot.py      Claude chatbot that reads the live stock
    ├── notifications.py, signals.py   WhatsApp stock alerts
    ├── management/commands/test_whatsapp.py
    ├── templates/      base, public_list, dashboard, form, chat, login
    └── static/eggs/style.css
```

## 11. Push to GitHub
```bash
git init
git add .
git commit -m "Egg supplier app with chatbot and WhatsApp"
git branch -M main
git remote add origin https://github.com/Vishnu-Priya2004/egg-supplier.git
git push -u origin main
```
`.env` is in `.gitignore`: never upload your API key or Twilio token. Check with `git status` that `.env` is not listed before you commit.

## 12. Common errors
| Problem | Fix |
|---|---|
| `No module named 'django'` (or `anthropic`, `twilio`) | Activate the venv, then `pip install -r requirements.txt` |
| `TemplateDoesNotExist` | Folder must be `eggs/templates/eggs/`, and `'eggs'` must be in `INSTALLED_APPS` |
| `no such table` | Run `makemigrations eggs` then `migrate` |
| CSS not loading | Restart the server, check `eggs/static/eggs/style.css` |
| Chat says "ANTHROPIC_API_KEY is missing" | `.env` must be next to `manage.py`; restart `runserver` after editing it |
| Chat says "could not answer" | Read the terminal. Usually a wrong key, no credit, or no internet |
| Chat says "Too many messages" | The 30-per-hour limit. Wait, or raise `limit` in `_rate_limited` in `views.py` |
| Logout gives 405 | Logout must be a POST form (already done in `base.html`) |

## 13. Next steps
- Orders, so quantity drops automatically when a customer orders
- Store chat history in the database instead of memory
- Deploy on Render or PythonAnywhere (`DEBUG=False`, set `ALLOWED_HOSTS` and a real `SECRET_KEY`, use `whitenoise`, set keys as environment variables)
