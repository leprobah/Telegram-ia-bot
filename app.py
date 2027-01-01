import os, requests, base64
from flask import Flask, request

app = Flask(__name__)
TG = os.environ["TELEGRAM_TOKEN"]
GEM = os.environ["GEMINI_API_KEY"]
MEMOIRE = {}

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
    text = msg.get("text", "") or msg.get("caption", "")
    media = (msg.get("photo") or [None])[-1] or msg.get("voice") or msg.get("audio")
    if not chat_id or not text and not media:
        return "ok"
    if text == "/start":
        reply = "Salut ! Je suis ton bot IA. Écris-moi, on discute."
    else:
        historique = "\n".join(MEMOIRE.get(chat_id, [])[-20:])
        consigne = "Réponds en français, simplement et amicalement. Voici la conversation précédente, souviens-t'en :\n" + historique + "\n\nNouveau message : "                       
        parts = [{"text": "Réponds en français, simplement et amicalement. " + (text or "Décris cette image, ou réponds à ce message vocal.")}]
        parts = [{"text": consigne + (text or "Décris cette image, ou réponds à ce message vocal.")}]
        if media:
            chemin = requests.get(f"https://api.telegram.org/bot{TG}/getFile", params={"file_id": media["file_id"]}).json()["result"]["file_path"]
            fichier = requests.get(f"https://api.telegram.org/file/bot{TG}/{chemin}").content
            mime = "image/jpeg" if msg.get("photo") else "audio/ogg"
            parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(fichier).decode()}})
        r = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",
            headers={"x-goog-api-key": GEM, "Content-Type": "application/json"},
            json={"contents": [{"parts":parts}]}, # [{"text": "Réponds en français, simplement et amicalement. " + text}]}]},
            timeout=60,
        )
        try:
            reply = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            reply = r.text + "Désolé, je n'ai pas pu répondre. Réessaie."
    MEMOIRE.setdefault(chat_id, []).extend([f"Utilisateur : {text or '[image ou vocal envoyé]'}", f"Bot : {reply}"])
    requests.post(f"https://api.telegram.org/bot{TG}/sendMessage", json={k: v for k, v in {"chat_id": chat_id, "text": reply, "business_connection_id": msg.get("business_connection_id")}.items() if v is not None})
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
