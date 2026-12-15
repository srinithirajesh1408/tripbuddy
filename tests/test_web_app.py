import json
import os
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import chatbot
import web_app


class TripBuddyWebTests(unittest.TestCase):
    def setUp(self):
        web_app.HISTORIES.clear()
        self.client = web_app.app.test_client()
        self.api_key_patch = patch.object(web_app, "API_KEY", None)
        self.api_key_patch.start()
        self.addCleanup(self.api_key_patch.stop)

    def post_chat(self, message, conversation_id=None, **extra):
        payload = {
            "message": message,
            "conversation_id": conversation_id or str(uuid.uuid4()),
        }
        payload.update(extra)
        return self.client.post("/api/chat", json=payload)

    def test_serves_page_assets_and_reports_fallback_status(self):
        for path in ("/", "/index.html", "/styles.css", "/app.js"):
            with self.subTest(path=path):
                with self.client.get(path) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.get_data())

        self.assertEqual(
            self.client.get("/api/status").get_json(),
            {"gemini_enabled": False},
        )

    def test_fallback_chat_and_invalid_requests(self):
        response = self.post_chat("packing list")
        self.assertEqual(response.status_code, 200)
        self.assertIn("pack", response.get_json()["answer"].lower())

        self.assertEqual(
            self.client.post("/api/chat", data="{}", content_type="text/plain")
            .status_code,
            415,
        )
        self.assertEqual(
            self.client.post(
                "/api/chat", data="{", content_type="application/json"
            ).status_code,
            400,
        )
        invalid_id = self.post_chat("hello", conversation_id="invalid")
        self.assertEqual(invalid_id.status_code, 400)
        self.assertEqual(
            self.post_chat("x" * (web_app.MAX_MESSAGE_LENGTH + 1)).status_code,
            413,
        )

    def test_gemini_receives_prior_turns_for_conversation(self):
        conversation_id = str(uuid.uuid4())
        observed_histories = []

        def fake_gemini(message, api_key, model, history):
            observed_histories.append(list(history))
            history.extend(
                [
                    {"role": "user", "parts": [{"text": message}]},
                    {"role": "model", "parts": [{"text": "reply"}]},
                ]
            )
            return "reply"

        with patch.object(web_app, "API_KEY", "test-key"), patch.object(
            web_app.chatbot, "get_gemini_response", side_effect=fake_gemini
        ):
            first = self.post_chat("first question", conversation_id)
            second = self.post_chat("follow-up", conversation_id)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(len(observed_histories[0]), 0)
        self.assertEqual(len(observed_histories[1]), 2)

    def test_gemini_failures_return_json_gateway_error(self):
        with patch.object(web_app, "API_KEY", "test-key"), patch.object(
            web_app.chatbot,
            "get_gemini_response",
            side_effect=RuntimeError("Gemini is unavailable."),
        ):
            response = self.post_chat("plan a trip")

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.get_json(), {"error": "Gemini is unavailable."})

    def test_gemini_request_and_history_format(self):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps(
            {"candidates": [{"content": {"parts": [{"text": "Try Kyoto in spring."}]}}]}
        ).encode()
        history = [{"role": "user", "parts": [{"text": "I like Japan."}]}]

        with patch.object(chatbot, "urlopen", return_value=response) as urlopen:
            answer = chatbot.get_gemini_response(
                "Suggest a destination.", "fake-key", "gemini-test", history
            )

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.method, "POST")
        self.assertEqual(
            parse_qs(urlsplit(request.full_url).query),
            {"key": ["fake-key"]},
        )
        self.assertEqual(
            payload["contents"],
            history[:1] + [{"role": "user", "parts": [{"text": "Suggest a destination."}]}],
        )
        self.assertEqual(answer, "Try Kyoto in spring.")
        self.assertEqual(history[-1], {"role": "model", "parts": [{"text": answer}]})

    def test_gemini_settings_load_from_environment(self):
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "fake-key", "GEMINI_MODEL": "gemini-test"},
            clear=True,
        ):
            api_key, model = chatbot.load_settings(
                env_path=Path("__tripbuddy_missing_env_file__")
            )

        self.assertEqual(api_key, "fake-key")
        self.assertEqual(model, "gemini-test")


if __name__ == "__main__":
    unittest.main()
