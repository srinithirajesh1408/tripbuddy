"""Serve the Trip Buddy webpage and its local chat API."""

import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import chatbot


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
API_KEY, MODEL = chatbot.load_settings()
PORT = int(os.environ.get("PORT", "8000"))
RENDER_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").lower()
SERVER_HOST = "0.0.0.0" if RENDER_HOSTNAME else "127.0.0.1"
ALLOWED_HOSTS = (
    {RENDER_HOSTNAME}
    if RENDER_HOSTNAME
    else {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
)
HISTORIES = {}
HISTORIES_LOCK = threading.Lock()
MAX_MESSAGE_LENGTH = 4000
MAX_REQUEST_SIZE = 16_384
MAX_CONVERSATIONS = 100
MAX_HISTORY_MESSAGES = 20
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


class TripBuddyHandler(BaseHTTPRequestHandler):
    """Handle static assets and chat requests for the local web app."""

    def _is_allowed_host(self):
        return self.headers.get("Host", "").lower() in ALLOWED_HOSTS

    def _send_bytes(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body)

    def do_GET(self):
        if not self._is_allowed_host():
            self._send_json(403, {"error": "This host is not allowed."})
            return

        path = urlsplit(self.path).path
        if path == "/api/status":
            self._send_json(200, {"gemini_enabled": bool(API_KEY)})
            return

        static_file = STATIC_FILES.get(path)
        if static_file is None:
            self._send_json(404, {"error": "Not found."})
            return

        filename, content_type = static_file
        body = (WEB_ROOT / filename).read_bytes()
        self._send_bytes(200, content_type, body)

    def do_POST(self):
        if not self._is_allowed_host():
            self._send_json(403, {"error": "This host is not allowed."})
            return
        if urlsplit(self.path).path != "/api/chat":
            self._send_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "Send the question as JSON."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid request size."})
            return
        if content_length <= 0 or content_length > MAX_REQUEST_SIZE:
            self._send_json(413, {"error": "Request is empty or too large."})
            return

        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "Request must contain valid JSON."})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": "Request must be a JSON object."})
            return

        message = payload.get("message")
        if not isinstance(message, str) or not message.strip():
            self._send_json(400, {"error": "Enter a trip question first."})
            return
        if len(message) > MAX_MESSAGE_LENGTH:
            self._send_json(413, {"error": "Please keep your question under 4000 characters."})
            return

        conversation_id = payload.get("conversation_id")
        if not isinstance(conversation_id, str):
            self._send_json(400, {"error": "Invalid conversation."})
            return
        try:
            conversation_id = str(uuid.UUID(conversation_id))
        except ValueError:
            self._send_json(400, {"error": "Invalid conversation."})
            return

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
            self._send_json(502, {"error": str(error)})
            return

        self._send_json(200, {"answer": answer})

    def log_message(self, format_string, *args):
        """Log requests without recording chat content."""
        super().log_message(format_string, *args)


def main():
    """Start the Trip Buddy web server on its configured interface."""
    server = ThreadingHTTPServer((SERVER_HOST, PORT), TripBuddyHandler)
    mode = "Gemini enabled" if API_KEY else "built-in answers"
    if RENDER_HOSTNAME:
        print(f"Trip Buddy ({mode}) is listening on port {PORT}")
    else:
        print(f"Trip Buddy ({mode}) is available at http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Trip Buddy.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
