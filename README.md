# SmartPlate AI

An AI-assisted household pantry and food-waste prevention web application aligned with **UN SDG 12: Responsible Consumption and Production**.

## Problem and SDG alignment
Households can over-purchase groceries when they do not have a clear view of existing stock. SmartPlate AI helps users track pantry items, use near-date ingredients first, and check existing stock before shopping. It supports **UN SDG 12: Responsible Consumption and Production**.

## Features
- Add and remove food items from a SQLite-backed inventory.
- Smart shopping check to identify items already present in the pantry.
- Date-based waste-risk alerts for items nearing their listed expiry / best-before date.
- Track listed expiry / best-before dates and highlight items due soon.
- Generate food-priority, meal and waste-reduction suggestions using Google Gemini.
- Built-in local recommendation fallback when no Gemini API key is configured.
- Record discarded food and the reason for waste.
- Responsive dashboard for desktop and mobile.

## Run locally

### 1. Create and activate a virtual environment

**Windows PowerShell**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Gemini (optional but recommended)
Copy `.env.example` to `.env` and add your Google AI Studio API key:
```env
GEMINI_API_KEY=your_api_key_here
```
Get an API key from https://aistudio.google.com/app/apikey. Never upload `.env` or expose your API key in frontend JavaScript or GitHub.

Without a key, the app still runs using its local recommendation engine. The interface identifies which mode generated the suggestions.

### 4. Start the application
```bash
python app.py
```
Open http://127.0.0.1:5000 in your browser.

## Demo walkthrough
1. Add tomatoes (expiry date in 2 days), bread (1 day), milk (4 days), and rice (20 days).
2. Check the inventory list and "Use soon" dashboard count.
3. Click **Analyse my inventory** to receive prioritisation and meal suggestions.
4. Add a waste entry to demonstrate the waste log.
5. Remove an inventory item to demonstrate CRUD functionality.

## Technology stack
- Frontend: HTML, CSS, JavaScript
- Backend: Python, Flask
- Database: SQLite
- Generative AI: Google Gemini API (`gemini-2.5-flash`)
- Local fallback: Python rule-based recommendation engine

## Project structure
```text
foodsave_ai/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## Important limitation
The application provides inventory-planning suggestions, not food-safety certification. Expiry and best-before labels have different meanings depending on the product and jurisdiction. Users should follow package instructions and authoritative food-safety guidance. The application does not test food or verify that it is safe to consume.

## Future scope
- Barcode scanning and OCR for automatically adding grocery products.
- Household accounts, shared inventories and shopping lists.
- Notifications for food approaching its listed expiry date.
- Recipe recommendations based on dietary preferences and available ingredients.
- Food donation / redistribution matching for restaurants and grocery stores.
- Analytics to estimate food waste by category, quantity and reason.
- Multilingual interface and voice-based item entry.
- Integration with grocery platforms and smart refrigerators.
