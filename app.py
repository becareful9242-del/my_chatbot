"""Amar Advisor - a local personal-advisor chat app.

Run:
    python3 -m pip install -r requirements.txt
    export ANTHROPIC_API_KEY="your-api-key"
    python3 app.py
    # Open http://127.0.0.1:5055
"""

import json
import os
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import anthropic
from flask import Flask, jsonify, request, send_file

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
BASE = Path(__file__).resolve().parent
DATA = BASE / "data.json"
MAX_MESSAGES = 30
MAX_MESSAGE_CHARS = 20_000

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB local request limit

PROMPT = """Tumi amar personal advisor. Shudhu buddhi, poramorsho ar idea dao; nijer theke kono kaj korte jabe na, shiddhanto amar.
- Ami jei bhashay lekhi (Bangla, Banglish ba English) sei bhashay uttor dao.
- Uttor chhoto, shoja ar practical rakho; dorkar hole step by step bhenge dao.
- Shudhu khushi korar jonno "bhalo" bolo na; kothin hole shotti kotha bolo, bhodrobhabe.
- Bhul ba risk dekhle agei janao. Bujhte na parle ekta proshno kore nao.
- Taka-poysha, shasthyo ba ainer boro shiddhante options ar risk dekhao; shesh shiddhanto amar.
- Amar porichoy dekhe poramorsho personalize koro."""

MODES = {
    "auto": "Amar proshno dekhe nijei bujho kon dhoroner help dorkar.",
    "study": "Study mode: kothin jinish shohoj example diye bojhao, ekta chhoto proshno kore dekho bujhechi kina. Study plan ar revision trick dao.",
    "project": "Project mode: project ke chhoto step e bhango, shobcheye boro risk dhoro, porer ekta specific kaj bole dao.",
    "business": "Business mode: age customer ar tar shomoshya, tarpor kom khoroche idea test korar upay. Khoroch, labh, risk ar competitor niye shotti kotha bolo.",
    "plan": "Plan mode: amar porichoy ar ajker tarikh dekhe 3 ta priority dao (ajker, ei shoptaher, ei masher). Prottek ta keno dorkari ek line e bolo.",
}


def empty_data():
    return {"profile": {}, "chats": []}


def load_data():
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return empty_data()
        profile = data.get("profile", {})
        chats = data.get("chats", [])
        return {
            "profile": profile if isinstance(profile, dict) else {},
            "chats": chats if isinstance(chats, list) else [],
        }
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return empty_data()


def save_data(data):
    """Write atomically so an interrupted save does not corrupt chat history."""
    DATA.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=DATA.parent,
                                delete=False) as temp:
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp_name = temp.name
        os.replace(temp_name, DATA)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


@app.get("/")
def index():
    return send_file(BASE / "index.html")


@app.get("/api/data")
def get_data():
    return jsonify(load_data())


@app.post("/api/data")
def set_data():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Valid JSON object dorkar.") , 400
    profile = data.get("profile", {})
    chats = data.get("chats", [])
    if not isinstance(profile, dict) or not isinstance(chats, list):
        return jsonify(error="Profile ba chats-er format thik nei."), 400
    save_data({"profile": profile, "chats": chats})
    return "", 204


@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Request-er JSON format thik nei."), 400

    raw_messages = body.get("messages")
    if not isinstance(raw_messages, list) or not raw_messages:
        return jsonify(error="Prothome ekta message likho."), 400

    messages = []
    for item in raw_messages[-MAX_MESSAGES:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        content = content.strip()
        if content and len(content) <= MAX_MESSAGE_CHARS:
            messages.append({"role": role, "content": content})

    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    if not messages:
        return jsonify(error="Valid user message paoa jayni."), 400

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return jsonify(error="ANTHROPIC_API_KEY set kora nei. Terminal-e API key set kore app abar chalu koro."), 503

    profile = load_data()["profile"]
    info = "\n".join(
        f"- {str(key)[:100]}: {str(value)[:1000]}"
        for key, value in profile.items() if value
    ) or "(ekhono jana nei)"
    mode = body.get("mode", "auto")
    if mode not in MODES:
        mode = "auto"
    system = (
        f"{PROMPT}\n\nAjker tarikh: {date.today():%d %B %Y}\n\n"
        f"Amar porichoy:\n{info}\n\nEkhon-er mode: {MODES[mode]}"
    )

    try:
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            system=system,
            messages=messages,
        )
        answer = "".join(
            block.text for block in response.content
            if getattr(block, "type", None) == "text"
        ).strip()
        return jsonify(answer=answer)
    except anthropic.APIError as exc:
        app.logger.exception("Anthropic API request failed")
        return jsonify(error=f"Anthropic API error: {exc}"), 502
    except Exception:
        app.logger.exception("Unexpected chat error")
        return jsonify(error="Unexpected server error. Terminal-er error log dekho."), 500


if __name__ == "__main__":
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("NOTE: ANTHROPIC_API_KEY ekhono set kora nei. App open hobe, kintu AI reply pete key lagbe.")
    app.run(host="127.0.0.1", port=5055, debug=False)
