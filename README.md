# BUG HUNTER

BUG HUNTER is a planned AI-assisted static code-review web app for students and beginner developers. The project skeleton is set up, and application behavior is not implemented yet.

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

## Run the Placeholder Application

There is no application behavior in this prompt.

```powershell
python app.py
python -m streamlit run app.py
```

The Streamlit placeholder can be run, but it does not yet display a UI. The FastAPI placeholder will only expose an application object once implemented.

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
