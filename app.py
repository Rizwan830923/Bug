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
            with st.spinner("Reviewing code..."):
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
            st.subheader("Likely cause and correction")
            st.write(result["review"])
            st.subheader("Verification")
            st.info(
                "Review the suggestion and manually test relevant cases. "
                "BUG HUNTER does not run submitted code."
            )

            st.subheader("Sources")
            try:
                sources = backend.retrieve_relevant_passages(
                    " ".join((code, error_message, question))
                )
            except (OSError, UnicodeError):
                st.warning("Local reference sources could not be loaded.")
            else:
                st.caption(
                    "Related local guidance selected by keyword; these passages "
                    "are not claimed as proof of the AI review."
                )
                if sources:
                    for source in sources:
                        st.markdown(f"**{source['source']}**")
                        st.write(source["excerpt"])
                else:
                    st.info("No matching local references were found.")

            user_message = question.strip() or "Code review request"
            try:
                with st.spinner("Saving conversation history..."):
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
                st.caption(f"Conversation ID: {history['conversation_id']}")

st.subheader("Current conversation history")
conversation_id = st.session_state.get("conversation_id")
if conversation_id is None:
    st.info("No saved conversation yet. Submit a review to start one.")
else:
    try:
        history = backend.load_conversation_history(conversation_id)
    except (OSError, sqlite3.Error):
        st.warning("Conversation history could not be loaded.")
    else:
        if history["messages"]:
            for message in history["messages"]:
                st.markdown(f"**{message['role'].title()}**")
                st.write(message["content"])
        else:
            st.info("This conversation has no saved messages yet.")
