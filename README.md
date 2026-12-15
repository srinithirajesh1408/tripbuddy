# Trip Buddy

Trip Buddy is a responsive trip-planning chat webpage.

The Python backend is a Flask app in `web_app.py`; it serves the frontend and
chat API together. Gemini calls stay on the backend, so the API key is never
sent to browser JavaScript.

## GitHub Pages

GitHub Pages serves the static frontend only. On GitHub Pages, Trip Buddy uses
built-in answers for common travel questions and does not call Gemini or require
an API key.

1. Push the `main` branch to GitHub.
2. In the repository, open **Settings → Pages** and set the source to **GitHub Actions**.
3. The workflow in `.github/workflows/pages.yml` publishes the `web` directory.

The project site URL is `https://srinithirajesh1408.github.io/tripbuddy/`.

## Deploy the complete app to Render

1. Push this repository to GitHub. Do not commit `.env`; it is ignored by Git.
2. In Render, choose **New → Blueprint** and connect this GitHub repository.
   Render will read `render.yaml` and create the web service.
3. In the Render service's environment settings, add `GEMINI_API_KEY` with
   your Gemini API key. Keep it as a secret environment variable; do not put it
   in source code or the browser.
4. Deploy the service. Render uses the following commands:

   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn web_app:app --bind 0.0.0.0:$PORT`

Render supplies `PORT`; the start command binds the Flask app to `0.0.0.0`.
Set `GEMINI_MODEL` optionally to select a Gemini model; otherwise the
application's configured default is used. The app also serves its HTML, CSS,
JavaScript, and chat API from the same service.

## Run locally

From the project directory in PowerShell, run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python web_app.py
```

Set `GEMINI_API_KEY` in a local `.env` file or in the current shell before
starting the server. The `.env` file is ignored by Git. Without an API key, the
app continues to provide its built-in travel answers.
