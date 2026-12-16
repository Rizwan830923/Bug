# BUG HUNTER Coding Rules

- Keep the implementation small, readable, and beginner-friendly.
- Separate Streamlit UI, shared backend logic, SQLite operations, AI integration, and REST API code.
- Use Python 3.11 or later.
- Use parameterised SQLite queries for every variable value.
- Never execute submitted code with `eval`, `exec`, shell commands, or a compiler.
- Never hard-code, print, or commit API keys or secrets.
- Load local secrets from `.env` and deployment secrets from environment variables.
- Use only the dependencies listed in `requirements.txt`.
- Store only a limited code excerpt and public, sample data.
- Handle missing configuration, AI failures, and database failures without exposing stack traces.
