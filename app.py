import os, requests
from flask import Flask, request

app = Flask(__name__)
TG = os.environ["TELEGRAM_TOKEN"]
GEM = os.environ["GEMINI_API_KEY"]

@app.route("/")
def home():
    return "Bot en ligne"
@app.route("/setup")
def setup():
    r = requests.get(f"https://api.telegram.org/bot{TG}/setWebhook", params={"url": "https://telegram-ia-bot-bd4e.onrender.com/webhook"})
    return r.text
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
        msg = data.get("message") or data.get("business_message", {})
    chat_id = msg.get("chat", {}).get("id")
    text = msg.get("text", "")
    if not chat_id or not text:
        return "ok"
    if text == "/start":
        reply = "Salut ! Je suis ton bot IA. Écris-moi, on discute."
    else:
        r = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",
            headers={"x-goog-api-key": GEM, "Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": "Réponds en français, simplement et amicalement. " + text}]}]},
            timeout=60,
        )
        try:
            reply = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            reply = r.text + "Désolé, je n'ai pas pu répondre. Réessaie."
    
    requests.post(f"https://api.telegram.org/bot{TG}/sendMessage", json={k: v for k, v in {"chat_id": chat_id, "text": reply, "business_connection_id": msg.get("business_connection_id")}.items() if v is not None})
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
