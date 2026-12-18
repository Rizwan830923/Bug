# BUG HUNTER

BUG HUNTER is a Streamlit app and FastAPI service for static, AI-assisted
Python code review. It can explain likely causes and corrections, show related
local debugging guidance, and save question/answer history. Submitted code is
never executed.

See the [Day 6 workshop demo script](docs/DEMO_SCRIPT.md) for a synthetic
TypeError walkthrough, local API demonstration, and deployment verification
checklist.

## Requirements

- Python 3.11 or later
- Git
- A Gemini API key for live AI reviews (not needed to launch the UI or API)

## Local setup

Open PowerShell in the cloned repository folder (the folder containing this
README), then check that Python 3.11 or later is available:

```powershell
python --version
```

Create and activate a virtual environment, then install the approved
dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create the local environment file and replace the placeholder with your own
Gemini key. Keep `.env` local; never commit or share it.

```powershell
Copy-Item .env.example .env
```

`GEMINI_MODEL` is optional and defaults to `gemini-4-hydrogen`.

## Run Streamlit

From the repository folder with the virtual environment active:

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).
The page shows the AI review under **Likely cause and correction**, a manual
verification reminder, related local keyword matches, and the current saved
conversation. It displays loading indicators while reviewing and saving.

![Streamlit code field with synthetic sample input](docs/screenshots/review-form.png)

## Run and use the API

In a second PowerShell terminal, activate the same virtual environment and run:

```powershell
python -m uvicorn api:app --reload
```

The local API is available at `http://127.0.0.1:8000`; interactive API
documentation is at `http://127.0.0.1:8000/docs`. Check health without an API
key:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"
```

`POST /api/review` accepts `code`, optional `error_message`, and optional
`question`. This synthetic example requires a valid Gemini key in `.env`:

```powershell
$body = @{
    code = "print(10 / 0)"
    error_message = "ZeroDivisionError: division by zero"
    question = "Why can this fail?"
} | ConvertTo-Json

$response = Invoke-WebRequest `
    -Uri "http://127.0.0.1:8000/api/review" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body

$response.StatusCode
$response.Content | ConvertFrom-Json
$conversationId = $response.Headers["X-Conversation-ID"]
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/history/$conversationId"
```

Rate limits return `429`; missing or invalid credentials, timeouts, and
malformed AI responses return safe `503` messages. A history persistence
failure returns a safe `500` response. The API stores the optional question
and AI response, not the submitted code or error text.

![API request editor with synthetic JSON sample data](docs/screenshots/api-review-example.png)

## Run tests

From the repository folder with the virtual environment active:

```powershell
python -m unittest discover -s tests -v
```

The AI and API tests use mocks; they do not require a live Gemini key.

## Privacy and limitations

- Code and error text are sent to the configured Gemini service for review.
  Use synthetic/public examples only; do not submit passwords, tokens,
  personal data, confidential code, or private source.
- BUG HUNTER does not execute, compile, or run tests on submitted code.
  Suggestions can be wrong; review them and test changes yourself.
- Source excerpts are keyword matches from local project documents. They are
  related references, not proof that the AI used or followed those sources.
- Conversation history stores the optional question and AI response, not the
  submitted code or error text.
- SQLite persistence is for demonstration. Files on Streamlit Community Cloud
  may not persist across restarts or redeployments.

## Deploy the Streamlit app

1. Push the project to a GitHub repository. Confirm `.env` and SQLite files
   are ignored and are not present in the commit.
2. In Streamlit Community Cloud, create an app from the repository, select
   the deployment branch, and set the main file to `app.py`.
3. In the app's **Settings → Secrets**, add your key as a TOML string. Replace
   the placeholder locally in the dashboard only; do not commit a real key:

   ```toml
   GEMINI_API_KEY = "replace-with-your-gemini-key"
   GEMINI_MODEL = "gemini-4-hydrogen"
   ```

4. Save the settings and deploy/reboot the app. The app reads Streamlit
   secrets, with local `.env`/environment variables also supported.

The FastAPI service is documented and runnable locally as shown above; this
README does not configure a separate hosted ASGI service for it.

## Screenshots

Screenshots in `docs/screenshots/` use synthetic inputs only. They do not
contain a real API key, personal data, or sensitive code.
