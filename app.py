import json
import os
from flask import Flask, render_template, request, jsonify, session
from openai import OpenAI

app = Flask(__name__)
app.secret_key = os.urandom(24)

with open("secret.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

API_KEY = CONFIG.get("p1", "") + CONFIG.get("p2", "")
BASE_URL = CONFIG.get("base_url", "https://nordrouter.ru")
DEFAULT_MODEL = CONFIG.get("chat_model", "gpt-6.2-astra")
SYSTEM_PROMPT = CONFIG.get("system_prompt", "Ты — Flask Have.")
INITIAL_CREDITS = 100

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

MODELS = {
    "Claude": [
        {"id": "claude-fable-5.2", "cost": 8, "icon": "claude"},
        {"id": "claude-opus-5.5", "cost": 15, "icon": "claude"},
        {"id": "claude-sonnet-5.5", "cost": 6, "icon": "claude"},
        {"id": "claude-opus-5", "cost": 12, "icon": "claude"}
    ],
    "GPT": [
        {"id": "gpt-6.2-astra", "cost": 15, "icon": "gpt"},
        {"id": "gpt-6.2-sol", "cost": 10, "icon": "gpt"},
        {"id": "gpt-6-astra", "cost": 12, "icon": "gpt"},
        {"id": "gpt-6-luna", "cost": 7, "icon": "gpt"},
        {"id": "gpt-5.6-sol", "cost": 6, "icon": "gpt"},
        {"id": "gpt-5.6-terra", "cost": 5, "icon": "gpt"},
        {"id": "gpt-5.6-luna", "cost": 4, "icon": "gpt"},
        {"id": "gpt-oss-120b", "cost": 3, "icon": "gpt"},
        {"id": "gpt-oss-20b", "cost": 1, "icon": "gpt"}
    ],
    "Gemini": [
        {"id": "gemini-4-carbon", "cost": 12, "icon": "gemini"},
        {"id": "gemini-4-neon", "cost": 8, "icon": "gemini"},
        {"id": "gemini-3.8-flash", "cost": 2, "icon": "gemini"},
        {"id": "gemini-3.1-pro", "cost": 6, "icon": "gemini"}
    ],
    "DeepSeek": [
        {"id": "deepseek-v4.1-flash", "cost": 2, "icon": "deepseek"},
        {"id": "deepseek-v4-pro", "cost": 7, "icon": "deepseek"},
        {"id": "deepseek-v4-flash", "cost": 2, "icon": "deepseek"}
    ],
    "Qwen": [
        {"id": "qwen-3.8-max", "cost": 8, "icon": "qwen"},
        {"id": "qwen-3.8-flash", "cost": 2, "icon": "qwen"},
        {"id": "qwen-3.6-plus", "cost": 4, "icon": "qwen"},
        {"id": "qwen-3.6-27b", "cost": 2, "icon": "qwen"}
    ],
    "Kimi": [
        {"id": "kimi-k3.1-pro", "cost": 8, "icon": "kimi"},
        {"id": "kimi-k3-pro", "cost": 6, "icon": "kimi"},
        {"id": "kimi-k2.6", "cost": 3, "icon": "kimi"}
    ],
    "GLM": [
        {"id": "glm-5.2", "cost": 6, "icon": "glm"},
        {"id": "glm-5.1", "cost": 4, "icon": "glm"}
    ],
    "Grok": [
        {"id": "grok-4.5", "cost": 10, "icon": "grok"},
        {"id": "grok-4.1", "cost": 6, "icon": "grok"}
    ],
    "Gemma / Llama": [
        {"id": "gemma-4", "cost": 1, "icon": "gemma"},
        {"id": "llama-4", "cost": 2, "icon": "llama"}
    ]
}

MODEL_COSTS = {m["id"]: m["cost"] for g in MODELS.values() for m in g}


@app.route("/")
def index():
    session.setdefault("history", [])
    session.setdefault("credits", INITIAL_CREDITS)
    return render_template("index.html", models=MODELS, default_model=DEFAULT_MODEL, credits=session["credits"])


@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "").strip()
    selected_model = data.get("model", DEFAULT_MODEL)
    if not user_message:
        return jsonify({"error": "Пустое сообщение"}), 400

    cost = MODEL_COSTS.get(selected_model, 5)
    current_credits = session.get("credits", INITIAL_CREDITS)
    if current_credits < cost:
        return jsonify({"error": f"Недостаточно кредитов! Нужно {cost} кр., у вас {current_credits} кр.", "credits": current_credits}), 402

    history = session.get("history", [])
    history.append({"role": "user", "content": user_message})
    try:
        response = client.chat.completions.create(
            model=selected_model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history
        )
        reply = response.choices.message.content
        current_credits -= cost
        session["credits"] = current_credits
        history.append({"role": "assistant", "content": reply})
        session["history"] = history
        return jsonify({"reply": reply, "model": selected_model, "cost": cost, "credits": current_credits})
    except Exception as e:
        return jsonify({"error": f"Ошибка API ({selected_model}): {str(e)}", "credits": current_credits}), 500


@app.route("/clear", methods=["POST"])
def clear():
    session["history"] = []
    return jsonify({"status": "cleared"})


@app.route("/refill", methods=["POST"])
def refill():
    session["credits"] = INITIAL_CREDITS
    return jsonify({"credits": INITIAL_CREDITS})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
