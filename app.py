"""Streamlit form for BUG HUNTER."""

import sqlite3

import streamlit as st
from openai import OpenAIError

import ai
import backend

st.set_page_config(page_title="BUG HUNTER", layout="centered")
st.markdown(
    """
    <style>
    :root {
        color-scheme: dark;
        --bug-bg: #080b16;
        --bug-panel: rgba(18, 24, 43, 0.78);
        --bug-border: rgba(148, 163, 255, 0.2);
        --bug-text: #edf2ff;
        --bug-muted: #a7b2cc;
        --bug-blue: #39c6ff;
        --bug-purple: #9b7bff;
        --bug-cyan: #62f0df;
    }

    .stApp {
        color: var(--bug-text);
        background:
            radial-gradient(ellipse 42% 34% at 8% 8%, rgba(39, 133, 255, 0.42), transparent 76%),
            radial-gradient(ellipse 38% 36% at 94% 10%, rgba(158, 73, 255, 0.4), transparent 74%),
            radial-gradient(ellipse 48% 42% at 54% 76%, rgba(20, 190, 207, 0.23), transparent 78%),
            radial-gradient(ellipse 32% 28% at 95% 91%, rgba(67, 93, 255, 0.3), transparent 76%),
            linear-gradient(145deg, #081a35 0%, #15102f 52%, #09252e 100%);
        background-attachment: fixed;
    }

    [data-testid="stHeader"] {
        background: rgba(8, 11, 22, 0.55);
    }

    .block-container {
        max-width: 920px;
        margin-top: 1.4rem;
        margin-bottom: 2rem;
        padding: 2.4rem 2rem 3.2rem;
        border: 2px solid transparent;
        border-radius: 28px;
        background:
            linear-gradient(145deg, rgba(10, 15, 32, 0.82), rgba(13, 17, 38, 0.78) 58%, rgba(10, 28, 40, 0.8)) padding-box,
            linear-gradient(135deg, rgba(57, 198, 255, 0.94), rgba(155, 123, 255, 0.96) 48%, rgba(98, 240, 223, 0.9)) border-box;
        background-size: 100% 100%, 400% 400%;
        background-position: 0 0, 0% 50%;
        animation: bug-border-flow 5s ease-in-out infinite, bug-border-glow 3s ease-in-out infinite;
        box-shadow:
            0 22px 72px rgba(0, 0, 0, 0.38),
            0 0 35px rgba(57, 143, 255, 0.14),
            0 0 64px rgba(155, 85, 255, 0.1),
            inset 0 1px rgba(255, 255, 255, 0.06);
        backdrop-filter: blur(20px);
    }

    @keyframes bug-border-flow {
        0%, 100% {
            background-position: 0 0, 0% 50%;
        }

        50% {
            background-position: 0 0, 100% 50%;
        }
    }

    @keyframes bug-border-glow {
        0%, 100% {
            box-shadow:
                0 22px 72px rgba(0, 0, 0, 0.38),
                0 0 35px rgba(57, 143, 255, 0.14),
                0 0 64px rgba(155, 85, 255, 0.1),
                inset 0 1px rgba(255, 255, 255, 0.06);
        }

        50% {
            box-shadow:
                0 22px 72px rgba(0, 0, 0, 0.38),
                0 0 46px rgba(57, 198, 255, 0.3),
                0 0 82px rgba(155, 123, 255, 0.24),
                0 0 110px rgba(98, 240, 223, 0.12),
                inset 0 1px rgba(255, 255, 255, 0.06);
        }
    }

    h1 {
        background: linear-gradient(95deg, var(--bug-blue), var(--bug-purple) 55%, var(--bug-cyan));
        background-clip: text;
        -webkit-background-clip: text;
        color: transparent;
        -webkit-text-fill-color: transparent;
        font-weight: 850 !important;
        letter-spacing: 0.045em;
        text-shadow: 0 0 34px rgba(89, 128, 255, 0.2);
    }

    [data-testid="stMarkdown"]:has(.bug-hunter-logo) {
        margin-bottom: -0.5rem;
    }

    .bug-hunter-logo {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 68px;
        height: 68px;
        border: 1px solid rgba(135, 174, 255, 0.3);
        border-radius: 20px;
        background: linear-gradient(145deg, rgba(50, 105, 210, 0.25), rgba(127, 65, 206, 0.2), rgba(34, 178, 191, 0.16));
        box-shadow: 0 0 30px rgba(78, 123, 255, 0.24), inset 0 1px rgba(255, 255, 255, 0.12);
    }

    .bug-hunter-logo svg {
        width: 48px;
        height: 48px;
        filter: drop-shadow(0 0 9px rgba(90, 211, 255, 0.55));
    }

    h2, h3 {
        color: #e6eaff !important;
        letter-spacing: 0.01em;
    }

    .stMarkdown p, [data-testid="stCaptionContainer"] {
        color: var(--bug-muted);
    }

    [data-testid="stForm"] {
        padding: 1.4rem;
        border: 1px solid var(--bug-border);
        border-radius: 20px;
        background: var(--bug-panel);
        box-shadow: 0 18px 55px rgba(0, 0, 0, 0.28), inset 0 1px rgba(255, 255, 255, 0.035);
        backdrop-filter: blur(18px);
    }

    [data-testid="stTextArea"] label p {
        color: #dce5ff;
        font-weight: 650;
    }

    [data-testid="stTextArea"] textarea {
        color: #e5eeff !important;
        background:
            radial-gradient(ellipse at 0% 0%, rgba(47, 117, 230, 0.14), transparent 65%),
            linear-gradient(135deg, rgba(16, 22, 43, 0.96), rgba(18, 19, 43, 0.95) 58%, rgba(12, 34, 44, 0.93)) !important;
        border: 1px solid rgba(126, 151, 233, 0.42) !important;
        border-radius: 12px !important;
        caret-color: var(--bug-cyan);
        box-shadow: inset 0 0 24px rgba(65, 93, 183, 0.1), 0 0 16px rgba(52, 115, 224, 0.08);
        transition: border-color 160ms ease, box-shadow 160ms ease, background 160ms ease;
    }

    [data-testid="stTextArea"] textarea:hover {
        border-color: rgba(109, 191, 255, 0.72) !important;
        box-shadow: inset 0 0 24px rgba(65, 93, 183, 0.14), 0 0 18px rgba(52, 145, 255, 0.16);
    }

    [data-testid="stTextArea"] textarea:focus {
        border-color: #69dfff !important;
        box-shadow:
            0 0 0 1px rgba(105, 223, 255, 0.8),
            0 0 22px rgba(57, 198, 255, 0.28),
            0 0 34px rgba(155, 123, 255, 0.15) !important;
    }

    [data-testid="stFormSubmitButton"] button {
        min-height: 2.8rem;
        border: 1px solid rgba(179, 201, 255, 0.28);
        border-radius: 12px;
        color: #ffffff;
        background: linear-gradient(105deg, #2879e8, #7655e8 58%, #168eaa);
        font-weight: 700;
        box-shadow: 0 8px 26px rgba(75, 91, 225, 0.3);
        transition: transform 160ms ease, box-shadow 160ms ease, filter 160ms ease;
    }

    [data-testid="stFormSubmitButton"] button:hover {
        color: #ffffff;
        filter: brightness(1.12);
        transform: translateY(-1px);
        box-shadow: 0 12px 32px rgba(75, 111, 245, 0.4);
    }

    [data-testid="stFormSubmitButton"] button:focus-visible {
        outline: 2px solid var(--bug-cyan);
        outline-offset: 3px;
    }

    [data-testid="stAlert"] {
        border: 1px solid rgba(115, 150, 255, 0.24);
        border-radius: 14px;
        background: rgba(26, 35, 62, 0.72);
        color: var(--bug-text);
    }

    [data-testid="stAlert"] p {
        color: var(--bug-text);
    }

    [data-testid="stSpinner"] p {
        color: #c8d8ff;
    }

    .bug-analysis-animation {
        display: flex;
        align-items: center;
        gap: 0.9rem;
        width: fit-content;
        margin: 0.35rem 0 1rem;
        padding: 0.75rem 1rem;
        border: 1px solid rgba(57, 198, 255, 0.28);
        border-radius: 14px;
        background: linear-gradient(110deg, rgba(14, 31, 57, 0.94), rgba(24, 19, 51, 0.92));
        box-shadow: 0 0 24px rgba(57, 143, 255, 0.14);
    }

    .bug-analysis-icon {
        flex: 0 0 44px;
        width: 44px;
        height: 44px;
        filter: drop-shadow(0 0 8px rgba(57, 198, 255, 0.55));
    }

    .bug-analysis-icon svg {
        width: 100%;
        height: 100%;
    }

    .bug-analysis-orbit {
        transform-origin: 26px 26px;
        animation: bug-analysis-spin 2s linear infinite;
    }

    .bug-analysis-body {
        animation: bug-analysis-pulse 1.5s ease-in-out infinite;
    }

    .bug-analysis-copy strong {
        display: block;
        color: #e7f6ff;
        font-size: 0.92rem;
    }

    .bug-analysis-copy span {
        display: block;
        margin-top: 0.2rem;
        color: #a7b2cc;
        font-size: 0.8rem;
    }

    .bug-analysis-progress {
        width: 170px;
        height: 3px;
        margin-top: 0.55rem;
        overflow: hidden;
        border-radius: 4px;
        background: rgba(138, 157, 202, 0.2);
    }

    .bug-analysis-progress::after {
        display: block;
        width: 38%;
        height: 100%;
        border-radius: inherit;
        background: linear-gradient(90deg, var(--bug-blue), var(--bug-purple), var(--bug-cyan));
        box-shadow: 0 0 10px rgba(57, 198, 255, 0.7);
        content: "";
        animation: bug-analysis-scan 1.35s ease-in-out infinite;
    }

    @keyframes bug-analysis-spin {
        to {
            transform: rotate(360deg);
        }
    }

    @keyframes bug-analysis-pulse {
        0%, 100% {
            opacity: 0.78;
        }

        50% {
            opacity: 1;
        }
    }

    @keyframes bug-analysis-scan {
        0% {
            transform: translateX(-110%);
        }

        100% {
            transform: translateX(280%);
        }
    }

    [data-testid="stCodeBlock"] {
        border: 1px solid var(--bug-border);
        border-radius: 12px;
        overflow: hidden;
    }

    @media (max-width: 640px) {
        .block-container {
            margin: 0.6rem 0.35rem 1.2rem;
            padding: 1.6rem 1rem 2.5rem;
            border-radius: 20px;
        }

        [data-testid="stForm"] {
            padding: 1rem;
            border-radius: 16px;
        }

        h1 {
            font-size: 2.2rem !important;
        }
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            scroll-behavior: auto !important;
            transition-duration: 0.01ms !important;
        }

        .block-container {
            animation: none;
        }

        .bug-analysis-orbit,
        .bug-analysis-body,
        .bug-analysis-progress::after {
            animation: none;
        }

    }
    </style>
    """,
    unsafe_allow_html=True,
)
logo_col, title_col = st.columns([0.16, 0.84], vertical_alignment="center")
with logo_col:
    st.markdown(
        """
        <div class="bug-hunter-logo" role="img" aria-label="BUG HUNTER logo">
            <svg viewBox="0 0 64 64" aria-hidden="true">
                <defs>
                    <linearGradient id="bug-logo-gradient" x1="0" y1="0" x2="1" y2="1">
                        <stop offset="0%" stop-color="#39c6ff"/>
                        <stop offset="52%" stop-color="#9b7bff"/>
                        <stop offset="100%" stop-color="#62f0df"/>
                    </linearGradient>
                </defs>
                <g fill="none" stroke="url(#bug-logo-gradient)" stroke-linecap="round" stroke-linejoin="round" stroke-width="3">
                    <path d="M27 13 22 7M37 13l5-6"/>
                    <path d="M22 29 13 24M22 37l-9 2M42 29l9-5M42 37l9 2"/>
                    <path d="M26 45 21 52M38 45l5 7"/>
                </g>
                <circle cx="32" cy="19" r="6" fill="url(#bug-logo-gradient)"/>
                <path d="M23 31c0-5 4-8 9-8s9 3 9 8v9c0 8-4 13-9 13s-9-5-9-13z" fill="url(#bug-logo-gradient)"/>
                <path d="M24 34h16M24 40h16" fill="none" stroke="#10152b" stroke-linecap="round" stroke-width="2"/>
            </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )
with title_col:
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
    submitted = st.form_submit_button("Detect Bug")

if submitted:
    if not code.strip():
        st.error("Please paste Python code before submitting.")
    else:
        analysis_status = st.empty()
        try:
            try:
                with st.spinner("Reviewing code..."):
                    analysis_status.markdown(
                        """
                        <div class="bug-analysis-animation" role="status" aria-live="polite">
                            <div class="bug-analysis-icon" aria-hidden="true">
                                <svg viewBox="0 0 52 52">
                                    <circle class="bug-analysis-orbit" cx="26" cy="26" r="22"
                                            fill="none" stroke="#62f0df" stroke-width="2"
                                            stroke-dasharray="28 110"/>
                                    <g fill="none" stroke="#39c6ff" stroke-width="2"
                                       stroke-linecap="round" stroke-linejoin="round">
                                        <path d="M22 17 18 12M30 17l4-5M20 24l-7-4M20 30l-7 3M32 24l7-4M32 30l7 3M22 36l-4 5M30 36l4 5"/>
                                    </g>
                                    <path class="bug-analysis-body"
                                          d="M20 22c0-4 2-6 6-6s6 2 6 6v8c0 7-2 11-6 11s-6-4-6-11z"
                                          fill="#143a5d" stroke="#62f0df" stroke-width="2"/>
                                    <path d="M26 17v22" stroke="#62f0df" stroke-width="1.5"/>
                                </svg>
                            </div>
                            <div class="bug-analysis-copy">
                                <strong>Scanning your code</strong>
                                <span>Looking for potential bugs and fixes</span>
                                <div class="bug-analysis-progress"></div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    result = backend.review_submission(code, error_message, question)
            finally:
                analysis_status.empty()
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
