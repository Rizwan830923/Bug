# BUGHUNTER Day 6 Demo Script

**Target length:** 6 minutes
**Use:** Synthetic examples only. BUG HUNTER reviews text; it never executes,
compiles, or tests submitted code.

## Deployment status gate

At script preparation, no public Streamlit app or hosted FastAPI URL has been
verified. Do not describe the MVP as deployed or substitute a guessed URL.
Before a hosted demo, publish the app source, deploy `app.py` to Streamlit
Community Cloud, configure `GEMINI_API_KEY` in that app's Secrets settings,
and record the verified app URL here: **Pending deployment.**

FastAPI is a separate service and is not deployed by Streamlit Community
Cloud. The API walkthrough below uses the local service. Only give a hosted
API URL if the team has separately deployed and verified one.

## Speakers and flow

### 0:00–0:45 — Rizwan: purpose and safe sample

Introduce BUG HUNTER as a static Python debugging assistant. Remind the
audience not to submit private code or credentials. Paste this synthetic
example into the Python code field:

```python
def add_tax(price, rate):
    return price + rate

add_tax("100", 0.18)
```

Paste this synthetic error:

```text
Traceback (most recent call last):
  File "sample.py", line 4, in <module>
    add_tax("100", 0.18)
  File "sample.py", line 2, in add_tax
    return price + rate
TypeError: can only concatenate str (not "float") to str
```

Ask: **“Why does this TypeError happen, and what should I check?”**

### 0:45–2:00 — Dileep Kumar: Streamlit review and local references

Submit the example and discuss the review as an AI suggestion, not a proven
diagnosis. Point out the verification reminder and the **Sources** panel.
Sources are up to three local keyword-matched excerpts shown as references;
they are not citations used to ground the AI response.

### 2:00–3:00 — Rizwan: traceback line tool

Explain that the only AI-callable tool is `locate_error_line`. If requested by
the model, it parses the traceback's last frame and returns the matching
submitted source line, capped at one line of text. It never runs the source.
Tool selection is model-dependent, so do not promise it will be called on
every review. The automated tool-flow tests use mocked model responses.

### 3:00–4:30 — Sudharshan: REST API

The public API deployment is not verified; demonstrate the documented local
FastAPI service instead. In a second terminal, start it:

```powershell
python -m uvicorn api:app --reload
```

Check health without a Gemini key:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"
```

Open `http://127.0.0.1:8000/docs` to show `POST /api/review` and
`GET /api/history/{conversation_id}`. If a valid key has already been
configured locally, send the same synthetic TypeError example to
`POST /api/review` with this body:

```json
{
  "code": "def add_tax(price, rate):\n    return price + rate\n\nadd_tax(\"100\", 0.18)",
  "error_message": "TypeError: can only concatenate str (not \"float\") to str",
  "question": "Why does this TypeError happen, and what should I check?"
}
```

In Swagger UI, choose **Try it out**, paste the body, and select **Execute**.
Otherwise show the health response and explain that a review request needs
Gemini credentials. Never enter or display the key during the demo. The review
endpoint saves the question and answer, not the submitted code or error text.

### 4:30–5:30 — Praveen Kumar: safety and verification

Restate that code is not executed, compiled, or tested by the app. Explain
that AI answers can be wrong and should be manually checked. The repeatable
automated suite uses mocks and does not prove live Gemini output:

```powershell
python -m unittest discover -s tests -v
```

### 5:30–6:00 — All: hosted verification checklist

Only after deployment is complete:

1. Open the recorded Streamlit Community Cloud URL and confirm the page loads.
2. Submit the synthetic TypeError sample and confirm a review, verification
   reminder, and related local references appear.
3. Confirm no secrets appear in the page or screenshots and do not claim the
   sample was run.
4. If a separate FastAPI host exists, verify its `/api/health` endpoint and
   synthetic `/api/review` request there; otherwise identify FastAPI as local
   only.

If any hosted URL or check is unavailable, state that it has not been verified
and use the local walkthrough above.

## Team code areas

- **Rizwan:** `backend.py` — request validation, review orchestration, and
  allow-listed tool dispatch.
- **Sudharshan:** `db.py` and `api.py` — parameterized SQLite conversation
  persistence and FastAPI routes.
- **Dileep Kumar:** `app.py` — Streamlit form, review display, and local
  reference panel.
- **Praveen Kumar:** `ai.py` and `tests/` — Gemini request handling, safe
  traceback text parsing, and mocked behavior tests.
