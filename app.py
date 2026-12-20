import os
import json
import sqlite3
from datetime import date, datetime
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
DB_PATH = os.getenv("DATABASE_PATH", "foodsave.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS foods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                quantity REAL NOT NULL DEFAULT 1,
                unit TEXT NOT NULL DEFAULT 'item',
                expiry_date TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Other',
                added_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS waste_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                food_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                reason TEXT NOT NULL,
                logged_at TEXT NOT NULL
            )
        """)

def days_left(expiry):
    try:
        return (date.fromisoformat(expiry) - date.today()).days
    except Exception:
        return 9999

def serialize_food(row):
    item = dict(row)
    item["days_left"] = days_left(item["expiry_date"])
    return item

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/foods", methods=["GET", "POST"])
def foods():
    if request.method == "GET":
        with db() as conn:
            rows = conn.execute("SELECT * FROM foods ORDER BY expiry_date ASC").fetchall()
        return jsonify([serialize_food(r) for r in rows])

    data = request.get_json(force=True)
    required = ["name", "expiry_date"]
    if any(not str(data.get(k, "")).strip() for k in required):
        return jsonify({"error": "Food name and expiry date are required."}), 400
    try:
        quantity = float(data.get("quantity", 1))
        if quantity <= 0:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"error": "Quantity must be a number greater than zero."}), 400

    with db() as conn:
        cur = conn.execute(
            """INSERT INTO foods (name, quantity, unit, expiry_date, category, added_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (data["name"].strip(), quantity, data.get("unit", "item"),
             data["expiry_date"], data.get("category", "Other"),
             datetime.now().isoformat(timespec="seconds"))
        )
        row = conn.execute("SELECT * FROM foods WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(serialize_food(row)), 201

@app.route("/api/foods/<int:food_id>", methods=["PUT", "DELETE"])
def delete_food(food_id):
    if request.method == "PUT":
        data = request.get_json(force=True)
        name = str(data.get("name", "")).strip()
        expiry = str(data.get("expiry_date", "")).strip()
        try:
            quantity = float(data.get("quantity", 1))
            date.fromisoformat(expiry)
            if not name or quantity <= 0: raise ValueError()
        except (TypeError, ValueError):
            return jsonify({"error": "Enter a valid name, quantity and date."}), 400
        with db() as conn:
            cur = conn.execute("UPDATE foods SET name=?, quantity=?, unit=?, expiry_date=?, category=? WHERE id=?", (name, quantity, data.get("unit", "item"), expiry, data.get("category", "Other"), food_id))
        if cur.rowcount == 0: return jsonify({"error": "Food item not found."}), 404
        return jsonify({"success": True})
    with db() as conn:
        cur = conn.execute("DELETE FROM foods WHERE id = ?", (food_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "Food item not found."}), 404
    return jsonify({"success": True})

@app.route("/api/waste", methods=["GET", "POST"])
def waste():
    if request.method == "GET":
        with db() as conn:
            rows = conn.execute("SELECT * FROM waste_log ORDER BY logged_at DESC LIMIT 20").fetchall()
        return jsonify([dict(r) for r in rows])
    data = request.get_json(force=True)
    name = str(data.get("food_name", "")).strip()
    reason = str(data.get("reason", "")).strip()
    try:
        quantity = float(data.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 0
    if not name or not reason or quantity <= 0:
        return jsonify({"error": "Enter food name, quantity and reason."}), 400
    with db() as conn:
        conn.execute(
            "INSERT INTO waste_log (food_name, quantity, reason, logged_at) VALUES (?, ?, ?, ?)",
            (name, quantity, reason, datetime.now().isoformat(timespec="seconds"))
        )
    return jsonify({"success": True}), 201

def local_recommendations(items):
    if not items:
        return {
            "mode": "Local recommendation engine",
            "summary": "Your inventory is empty. Add food items to receive recommendations.",
            "priority": [],
            "ideas": [],
            "tips": ["Plan your shopping list before buying groceries.",
                     "Store food according to its storage requirements."]
        }
    ranked = sorted(items, key=lambda x: x["days_left"])
    priority = []
    for item in ranked[:5]:
        d = item["days_left"]
        if d < 0:
            urgency = "Past the listed expiry date — check the label and condition; discard if unsafe."
        elif d == 0:
            urgency = "Listed expiry date is today — check freshness and use promptly if safe."
        elif d <= 3:
            urgency = f"Use soon — {d} day(s) until the listed expiry date."
        else:
            urgency = f"Plan to use within {d} day(s)."
        priority.append({"name": item["name"], "quantity": item["quantity"],
                         "unit": item["unit"], "advice": urgency})
    names = [x["name"].lower() for x in items]
    ideas = []
    if any("tomato" in n for n in names) and any("rice" in n for n in names):
        ideas.append({"name": "Tomato rice", "uses": "Tomatoes and rice",
                      "steps": "Cook rice, prepare a tomato masala, combine and season to taste."})
    if any("bread" in n for n in names) and any(("egg" in n or "milk" in n) for n in names):
        ideas.append({"name": "Bread toast or savoury bread bake", "uses": "Bread and available egg or milk",
                      "steps": "Use only fresh bread. Prepare a simple toast or baked dish with suitable ingredients."})
    if any("potato" in n for n in names) and any("onion" in n for n in names):
        ideas.append({"name": "Potato-onion curry", "uses": "Potatoes and onions",
                      "steps": "Cook chopped onion and potato with spices until fully cooked."})
    if not ideas:
        ideas.append({"name": "Flexible mixed meal", "uses": "Your available vegetables, grains or pulses",
                      "steps": "Choose ingredients that are still fresh, then prepare a simple soup, stir-fry or one-pot meal."})
    return {
        "mode": "Local recommendation engine",
        "summary": "Prioritise the items with the earliest listed expiry dates. These are planning suggestions, not food-safety certification.",
        "priority": priority,
        "ideas": ideas[:3],
        "tips": ["Follow the storage instructions on food packaging.",
                 "Do not taste food to decide whether it is safe.",
                 "When in doubt about food safety, discard it."]
    }

@app.route("/api/ai", methods=["POST"])
def ai_analysis():
    with db() as conn:
        rows = conn.execute("SELECT * FROM foods ORDER BY expiry_date ASC").fetchall()
    items = [serialize_food(r) for r in rows]
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        result = local_recommendations(items)
        result["notice"] = "Gemini API key not configured. Showing local recommendations."
        return jsonify(result)

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        prompt = f"""
You are SmartPlate AI, an assistant that helps reduce household food waste.
Analyse this inventory and return valid JSON only, with keys:
summary (string), priority (array of objects with name, quantity, unit, advice),
ideas (array of objects with name, uses, steps), tips (array of strings).
Suggest realistic meals using only listed ingredients where possible. Do not claim
food is safe based on expiry dates. Tell users to inspect packaging and follow
food safety guidance; never recommend tasting questionable food. Treat dates as
planning information, not proof of safety. Keep advice concise and practical.
Inventory: {json.dumps(items)}
"""
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )
        result = json.loads(response.text)
        result["mode"] = "Google Gemini AI"
        return jsonify(result)
    except Exception as exc:
        result = local_recommendations(items)
        result["mode"] = "Local fallback"
        result["notice"] = "AI service could not be reached. Local recommendations are displayed."
        app.logger.exception("Gemini request failed")
        return jsonify(result)

@app.route("/api/stats")
def stats():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
        expiring = conn.execute(
            "SELECT COUNT(*) FROM foods WHERE expiry_date <= ?",
            ((date.today().fromordinal(date.today().toordinal()+3)).isoformat(),)
        ).fetchone()[0]
        waste_count = conn.execute("SELECT COUNT(*) FROM waste_log").fetchone()[0]
        waste_qty = conn.execute("SELECT COALESCE(SUM(quantity), 0) FROM waste_log").fetchone()[0]
    return jsonify({"total": total, "expiring": expiring,
                    "waste_count": waste_count, "waste_qty": waste_qty})

@app.route("/api/shopping-check", methods=["POST"])
def shopping_check():
    data = request.get_json(force=True)
    name = str(data.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Enter an item to check."}), 400
    with db() as conn:
        rows = conn.execute("SELECT name, quantity, unit, expiry_date FROM foods ORDER BY expiry_date ASC").fetchall()
    matches = [dict(r) for r in rows if name.casefold() in r["name"].casefold() or r["name"].casefold() in name.casefold()]
    if matches:
        total = sum(float(m["quantity"]) for m in matches)
        units = ", ".join(sorted(set(m["unit"] for m in matches)))
        earliest = min(m["expiry_date"] for m in matches)
        result = {"status": "already_have", "headline": f"You already have {total:g} {units} of {name}.",
                  "detail": f"Your earliest listed date for this item is {earliest}. Check your current stock before buying more.", "matches": matches}
    else:
        result = {"status": "not_found", "headline": f"No matching {name} found in your inventory.",
                  "detail": "It may be useful to add it to your shopping list, but check your kitchen and storage first.", "matches": []}
    return jsonify(result)

@app.route("/api/predictions")
def predictions():
    with db() as conn:
        rows = conn.execute("SELECT * FROM foods ORDER BY expiry_date ASC").fetchall()
    items = [serialize_food(r) for r in rows]
    risks = []
    for item in items:
        d = item["days_left"]
        if d <= 3:
            level = "High" if d <= 1 else "Medium"
            risks.append({"name": item["name"], "quantity": item["quantity"], "unit": item["unit"],
                          "days_left": d, "risk": level,
                          "reason": "Listed date is today or has passed." if d <= 0 else "Listed date is within three days."})
    return jsonify({"count": len(risks), "items": risks,
                    "note": "This is a date-based planning alert, not a prediction of food safety or actual spoilage."})

init_db()
if __name__ == "__main__":
    app.run(debug=True)
