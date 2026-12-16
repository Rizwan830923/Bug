"""Streamlit form for BUG HUNTER."""

import streamlit as st

st.set_page_config(page_title="BUG HUNTER", layout="centered")
st.title("BUG HUNTER")
st.write("Describe a Python problem and paste your code below.")
st.warning(
    "Privacy notice: Use sample code only. Do not include passwords, API keys, "
    "personal information, or confidential code. Submitted code is not executed. "
    "AI review is not connected yet."
)

with st.form("debugging_form"):
    code = st.text_area("Python code", height=220)
    st.text_area("Error message (optional)", height=100)
    st.text_area("Question (optional)", height=100)
    submitted = st.form_submit_button("Submit")

if submitted:
    if not code.strip():
        st.error("Please paste Python code before submitting.")
    else:
        st.success("Form submitted. AI review is not connected yet.")
