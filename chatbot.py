"""A terminal trip-planning chatbot powered by the Gemini API."""

import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
SYSTEM_INSTRUCTION = (
    "You are Trip Buddy, a friendly travel-planning assistant. Answer "
    "questions about destinations, itineraries, packing, budgets, transport, "
    "food, and travel preparation. Be practical and concise. Do not claim to "
    "know live prices, weather, schedules, visa rules, or safety conditions; "
    "ask travelers to verify time-sensitive details with official sources."
)
RESPONSES = (
    (
        ("hello", "hi", "hey"),
        "Hi! I can help with trip planning. Ask about packing, budgeting, "
        "itineraries, transport, travel documents, safety, or when to go.",
    ),
    (
        ("pack", "packing", "luggage", "suitcase"),
        "For most trips, pack weather-appropriate clothes, comfortable shoes, "
        "any medicines, chargers, toiletries, and your travel documents. "
        "Check the forecast and baggage limits before you leave.",
    ),
    (
        ("budget", "cost", "expensive", "cheap", "money"),
        "Set a daily budget for lodging, food, transport, activities, and "
        "extras. Compare prices for your dates, keep a small emergency fund, "
        "and check foreign transaction fees if you are traveling abroad.",
    ),
    (
        ("itinerary", "plan", "days", "things to do", "activities"),
        "A balanced itinerary usually has one or two main activities each "
        "day, time for meals and travel, and a little flexibility. Tell me "
        "your destination, trip length, and interests for a more tailored plan.",
    ),
    (
        ("transport", "transit", "getting around", "train", "bus", "drive"),
        "Compare public transit, walking, and rideshare options for your "
        "destination. Check routes, operating hours, and ticket rules before "
        "you travel; renting a car may require an international driving permit.",
    ),
    (
        ("visa", "passport", "document", "entry requirement", "travel document"),
        "Entry rules depend on your citizenship and destination. Check the "
        "destination government's official immigration site and make sure "
        "your passport is valid for the required period.",
    ),
    (
        ("safe", "safety", "emergency"),
        "Review your government's current travel advice, save local emergency "
        "numbers, keep copies of important documents, and share your itinerary "
        "with someone you trust. For emergencies, contact local authorities.",
    ),
    (
        ("weather", "when should", "best time", "season", "climate"),
        "The best time depends on the destination and what you want to do. "
        "Check a current forecast close to departure and look into seasonal "
        "closures, local holidays, and peak-season prices.",
    ),
    (
        ("food", "eat", "restaurant", "diet"),
        "Look for well-reviewed local places and check opening hours. If you "
        "have allergies or dietary needs, learn how to explain them locally "
        "and confirm ingredients with the restaurant.",
    ),
)


def load_settings(env_path=None):
    """Load Gemini credentials from the environment or a local .env file."""
    settings = {}
    if env_path is None:
        env_path = Path(__file__).with_name(".env")

    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            name, separator, value = line.partition("=")
            if not separator:
                continue
            name = name.strip().upper()
            if name in {"GEMINI_API", "GEMINI_API_KEY", "GEMINI_MODEL"}:
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                settings[name] = value

    api_key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GEMINI_API")
        or settings.get("GEMINI_API_KEY")
        or settings.get("GEMINI_API")
    )
    model = os.environ.get("GEMINI_MODEL") or settings.get("GEMINI_MODEL") or MODEL
    return api_key, model


def get_response(message):
    """Return a local response for common trip-planning questions."""
    text = message.lower().strip()
    if not text:
        return "Please type a trip question, or type 'help' to see what I can do."

    if re.fullmatch(r"(?:help|what can you do|what can you help with)[?.! ]*", text):
        return (
            "Ask me about packing, budgets, itineraries, transport, travel "
            "documents, safety, weather, or food. For tailored suggestions, "
            "include your destination and trip dates."
        )

    words = set(re.findall(r"[a-z']+", text))
    for keywords, response in RESPONSES:
        if any(
            keyword in text if " " in keyword else keyword in words
            for keyword in keywords
        ):
            return response

    return (
        "I can help with packing, budgets, itineraries, transport, travel "
        "documents, safety, weather, and food. Try asking about one of those, "
        "and include your destination if you have one."
    )


def get_gemini_response(message, api_key, model, history):
    """Send a trip question and prior turns to Gemini and return its reply."""
    contents = history + [{"role": "user", "parts": [{"text": message}]}]
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 512},
    }
    query = urlencode({"key": api_key})
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?{query}"
    )
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code == 404:
            raise RuntimeError(
                f"Gemini model '{model}' was not found or is unavailable. "
                "Set GEMINI_MODEL in .env to a supported text model."
            ) from None
        raise RuntimeError(f"Gemini API returned HTTP {error.code}.") from None
    except URLError:
        raise RuntimeError("Could not connect to the Gemini API.") from None
    except TimeoutError:
        raise RuntimeError(
            "The Gemini API request timed out. Please try again."
        ) from None
    except json.JSONDecodeError as error:
        raise RuntimeError("Gemini returned an invalid JSON response.") from error

    candidates = result.get("candidates", [])
    if not candidates:
        raise RuntimeError("Gemini did not return a response. Try rephrasing.")

    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "\n".join(part["text"] for part in parts if "text" in part).strip()
    if not answer:
        raise RuntimeError("Gemini returned an empty response. Please try again.")

    history.extend(
        [
            {"role": "user", "parts": [{"text": message}]},
            {"role": "model", "parts": [{"text": answer}]},
        ]
    )
    return answer


def main():
    """Run the chatbot in an interactive terminal session."""
    api_key, model = load_settings()
    history = []
    if api_key:
        print("Trip Buddy: Gemini is ready. Ask a trip question or type 'quit'.")
    else:
        print(
            "Trip Buddy: GEMINI_API_KEY is missing from .env; using built-in "
            "trip answers. Type 'quit' to exit."
        )

    while True:
        try:
            message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nTrip Buddy: Safe travels!")
            break

        if message.strip().lower() in {"quit", "exit", "bye"}:
            print("Trip Buddy: Safe travels!")
            break

        try:
            if api_key:
                answer = get_gemini_response(message, api_key, model, history)
            else:
                answer = get_response(message)
            print(f"Trip Buddy: {answer}")
        except RuntimeError as error:
            print(f"Trip Buddy: {error}")


if __name__ == "__main__":
    main()