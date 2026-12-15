"""Flask web application for the Trip Buddy chat interface."""

import os
import threading
import uuid
from pathlib import Path

import chatbot
from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
API_KEY, MODEL = chatbot.load_settings()
PORT = int(os.environ.get("PORT", "8000"))
RENDER_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").lower()
SERVER_HOST = "0.0.0.0"
MAX_MESSAGE_LENGTH = 4000
MAX_REQUEST_SIZE = 16_384
MAX_CONVERSATIONS = 100
MAX_HISTORY_MESSAGES = 20
HISTORIES = {}
HISTORIES_LOCK = threading.Lock()

app = Flask(__name__, template_folder=str(WEB_ROOT), static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_SIZE


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'"
    )
    return response


@app.errorhandler(RequestEntityTooLarge)
def handle_request_too_large(_error):
    return jsonify({"error": "Request is empty or too large."}), 413


@app.get("/")
@app.get("/index.html")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    return jsonify({"gemini_enabled": bool(API_KEY)})


@app.get("/<path:filename>")
def static_files(filename):
    if filename == "index.html":
        return render_template("index.html")
    return send_from_directory(WEB_ROOT, filename)


@app.post("/api/chat")
def chat():
    if not request.is_json:
        return jsonify({"error": "Send the question as JSON."}), 415

    content_length = request.content_length
    if content_length is None or content_length <= 0:
        return jsonify({"error": "Request is empty or too large."}), 413
    if content_length > MAX_REQUEST_SIZE:
        return jsonify({"error": "Request is empty or too large."}), 413

    try:
        payload = request.get_json()
    except BadRequest:
        return jsonify({"error": "Request must contain valid JSON."}), 400
    if not isinstance(payload, dict):
        return jsonify({"error": "Request must be a JSON object."}), 400

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "Enter a trip question first."}), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify(
            {"error": "Please keep your question under 4000 characters."}
        ), 413

    conversation_id = payload.get("conversation_id")
    if not isinstance(conversation_id, str):
        return jsonify({"error": "Invalid conversation."}), 400
    try:
        conversation_id = str(uuid.UUID(conversation_id))
    except ValueError:
        return jsonify({"error": "Invalid conversation."}), 400

    try:
        if API_KEY:
            with HISTORIES_LOCK:
                history = HISTORIES.setdefault(conversation_id, [])
                answer = chatbot.get_gemini_response(
                    message, API_KEY, MODEL, history
                )
                history[:] = history[-MAX_HISTORY_MESSAGES:]
                if len(HISTORIES) > MAX_CONVERSATIONS:
                    oldest_id = next(iter(HISTORIES))
                    if oldest_id != conversation_id:
                        del HISTORIES[oldest_id]
        else:
            answer = chatbot.get_response(message)
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 502

    return jsonify({"answer": answer})


def main():
    """Run the Flask development server for local use."""
    mode = "Gemini enabled" if API_KEY else "built-in answers"
    if RENDER_HOSTNAME:
        print(f"Trip Buddy ({mode}) is listening on port {PORT}")
    else:
        print(f"Trip Buddy ({mode}) is available at http://127.0.0.1:{PORT}")
    app.run(host=SERVER_HOST, port=PORT)


if __name__ == "__main__":
    main()
