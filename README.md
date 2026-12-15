# Trip Buddy

Trip Buddy is a responsive trip-planning chat webpage.

## GitHub Pages

GitHub Pages serves the static frontend only. On GitHub Pages, Trip Buddy uses
built-in answers for common travel questions and does not call Gemini or require
an API key.

1. Push the `main` branch to GitHub.
2. In the repository, open **Settings → Pages** and set the source to **GitHub Actions**.
3. The workflow in `.github/workflows/pages.yml` publishes the `web` directory.

The project site URL is `https://srinithirajesh1408.github.io/tripbuddy/`.

## Local Gemini-backed app

To run the Python backend locally, set `GEMINI_API_KEY` in a local `.env` file
and run `python web_app.py`. The `.env` file is ignored by Git.
