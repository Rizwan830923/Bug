# BUG HUNTER

BUG HUNTER is an AI-assisted static code-review web app for students and beginner developers. It reviews submitted Python code without executing it.

## Technology

- Python 3.11 or later
- Streamlit
- FastAPI
- SQLite
- OpenAI-compatible Gemini client
- Keyword-based document retrieval

## Local Setup

1. Open a terminal in the project folder:
   ```powershell
   cd "C:\Users\user\OneDrive\Desktop\BUG HUNTER\bug-hunter"
   ```

2. Create and activate a virtual environment:
   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:
   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

4. Create your local environment file:
   ```powershell
   Copy-Item .env.example .env
   ```

5. Replace `your_gemini_api_key_here` in `.env` with a valid Gemini API key. Never commit `.env`.

## Run the Application

```powershell
python -m streamlit run app.py
```

To run the API locally:

```powershell
python -m uvicorn api:app --reload
```

The Streamlit page displays the review, manual-verification reminder, related local keyword matches, and current saved conversation history. FastAPI's interactive documentation is available at `http://127.0.0.1:8000/docs`. `POST /api/review` returns a static AI review and stores the optional question and response in conversation history, not the submitted code or error text. The conversation ID is returned in the `X-Conversation-ID` response header for use with `GET /api/history/{conversation_id}`. Rate limits return `429`; credential, timeout, and malformed-response failures return safe `503` messages; history save failures return a safe error instead of claiming the exchange was saved.

## Security and Privacy

- Do not paste passwords, tokens, private keys, personal data, or confidential code.
- Never execute submitted code.
- SQLite files and `.env` are excluded from Git.
- This project does not guarantee that reviewed code is bug-free.

## Git Safety Check

```powershell
git status --ignored
git check-ignore .env bug-hunter.db
```
