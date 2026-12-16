"""Streamlit form for BUG HUNTER."""

import sqlite3

import streamlit as st
from openai import OpenAIError

import ai
import backend

st.set_page_config(page_title="BUG HUNTER", layout="centered")
st.title("BUG HUNTER")
st.write("Describe a Python problem and paste your code below.")
st.warning(
    "Privacy notice: Use sample code only. Do not include passwords, API keys, "
    "personal information, or confidential code. Submitted code is not executed. "
    "AI review is static and may be incorrect."
)

with st.form("debugging_form"):
    code = st.text_area("Python code", height=220)
    error_message = st.text_area("Error message (optional)", height=100)
    question = st.text_area("Question (optional)", height=100)
    submitted = st.form_submit_button("Submit")

if submitted:
    if not code.strip():
        st.error("Please paste Python code before submitting.")
    else:
        try:
            result = backend.review_submission(code, error_message, question)
        except ValueError as error:
            st.error(str(error))
        except ai.AIConfigurationError:
            st.error("AI credentials are missing or invalid.")
        except ai.AIRateLimitError:
            st.error("The AI provider is rate limiting requests. Try again shortly.")
        except ai.AITimeoutError:
            st.error("The AI provider timed out. Try again.")
        except ai.AIMalformedResponseError:
            st.error("The AI provider returned an unusable response.")
        except (ai.AIServiceError, OpenAIError):
            st.error("AI review is temporarily unavailable.")
        else:
            st.subheader("Review")
            st.write(result["review"])
            user_message = question.strip() or "Code review request"
            try:
                history = backend.save_conversation_exchange(
                    user_message,
                    result["review"],
                    conversation_id=st.session_state.get("conversation_id"),
                )
            except (OSError, sqlite3.Error):
                st.warning(
                    "Review completed, but conversation history could not be saved."
                )
            else:
                st.session_state["conversation_id"] = history["conversation_id"]
                st.success("Review completed and saved to conversation history.")
                st.caption(
                    f"Conversation ID: {history['conversation_id']}"
                )
