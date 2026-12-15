# Trip Buddy

Trip Buddy is a responsive trip-planning chat webpage.

## GitHub Pages

The GitHub Actions workflow publishes the contents of `web/` as a static
website. The frontend files are:

- `web/index.html` — the main page and Trip Buddy interface.
- `web/styles.css` — the page styles.
- `web/app.js` — chat interactions and built-in travel answers.
- There are no separate image files; the page uses inline SVGs and CSS.

To publish, push to the `main` branch and set **Settings → Pages → Build and
deployment → Source** to **GitHub Actions**. The workflow verifies that
`web/index.html` exists and blocks environment files and Gemini API key
patterns before uploading the `web/` directory. Root-level Python files and
`.env` files are not part of the published artifact.

GitHub Pages only hosts static files and cannot execute the Python backend.
On the standard `github.io` URL, the chat interface remains available with its
built-in answers for common travel questions, but it does not call Gemini.
Gemini-powered responses and the backend chat/status APIs require a separately
hosted Python service; keep `GEMINI_API_KEY` on that server and never put it in
frontend JavaScript.

## Run the Python backend locally

The Python backend remains in `web_app.py` and `chatbot.py`. To run it locally,
use PowerShell from the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python web_app.py
```

Set `GEMINI_API_KEY` in a local `.env` file or in the current shell before
starting the server to enable Gemini. Keep `.env` out of Git; without a key,
the backend uses its built-in travel answers.
