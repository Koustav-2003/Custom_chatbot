import os
from pathlib import Path

import bcrypt
import httpx
import streamlit as st
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

st.set_page_config(
    page_title="The Anushka Project",
    page_icon="💬",
    layout="centered",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0b141a;
            color: #e9edef;
        }

        header[data-testid="stHeader"] {
            background-color: #0b141a;
        }

        .block-container {
            max-width: 850px;
            padding-top: 2rem;
            padding-bottom: 6rem;
        }

        h1, h2, h3, p {
            color: #e9edef;
        }

        .subtitle {
            color: #aebac1;
            margin-top: -12px;
            margin-bottom: 20px;
            font-size: 0.9rem;
        }

        [data-testid="stChatMessage"] {
            border-radius: 12px;
            background-color: #202c33;
            margin-bottom: 6px;
        }

        [data-testid="stChatMessageAvatarUser"]
            ~ [data-testid="stChatMessageContent"] {
            color: #e9edef;
        }

        [data-testid="stChatInput"] textarea {
            background-color: #202c33;
            color: #e9edef;
        }

        section[data-testid="stSidebar"] {
            background-color: #111b21;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

BACKEND_TOKEN = os.getenv("BACKEND_TOKEN", "")
APP_PASSWORD_HASH = os.getenv("APP_PASSWORD_HASH", "")


def api(method, path, **kwargs):
    with httpx.Client(timeout=110) as client:
        response = client.request(
            method,
            BACKEND_URL + path,
            headers={"X-App-Token": BACKEND_TOKEN},
            **kwargs,
        )
        response.raise_for_status()
        return response.json()


def error_text(exc):
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            return str(
                exc.response.json().get(
                    "detail",
                    "The request failed.",
                )
            )
        except ValueError:
            return "The backend returned an error."

    return "Cannot connect to the backend. Check that it is running."


def display_message(role, text):
    if role == "user":
        _, message_column = st.columns([1, 4])

        with message_column:
            with st.chat_message("user", avatar="🧑"):
                st.caption("You")
                st.write(text)

    else:
        message_column, _ = st.columns([4, 1])

        with message_column:
            with st.chat_message("assistant", avatar="💬"):
                st.caption("Anushka · simulation")
                st.write(text)


st.title("💬 The Anushka Project")

st.markdown(
    '<p class="subtitle">'
    "A private simulation, not the real person."
    "</p>",
    unsafe_allow_html=True,
)

if not APP_PASSWORD_HASH or len(BACKEND_TOKEN) < 32:
    st.error(
        "Set APP_PASSWORD_HASH and BACKEND_TOKEN "
        "in your .env file before starting."
    )
    st.stop()


if not st.session_state.get("authenticated"):
    with st.form("login"):
        password = st.text_input(
            "Password",
            type="password",
        )

        submitted = st.form_submit_button(
            "Sign in",
            use_container_width=True,
        )

    if submitted:
        try:
            valid = bcrypt.checkpw(
                password.encode(),
                APP_PASSWORD_HASH.encode(),
            )
        except (ValueError, TypeError):
            valid = False

        if valid:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error(
                "Incorrect password or invalid password configuration."
            )

    st.stop()


with st.sidebar:
    st.caption("Private conversation")

    if st.button("Sign out"):
        st.session_state.clear()
        st.rerun()

    if st.checkbox("I want to clear this conversation"):
        if st.button("Clear chat history"):
            try:
                api("DELETE", "/history")
                st.rerun()
            except httpx.HTTPError as exc:
                st.error(error_text(exc))


try:
    messages = api("GET", "/history")["messages"]
except httpx.HTTPError as exc:
    st.error(error_text(exc))
    st.stop()


for item in messages:
    display_message(
        item["role"],
        item["text"],
    )


if prompt := st.chat_input("Type a message"):
    display_message("user", prompt)

    try:
        with st.spinner("Typing…"):
            result = api(
                "POST",
                "/chat",
                json={"text": prompt},
            )

        for message in result["messages"]:
            display_message("assistant", message)

    except httpx.HTTPError as exc:
        st.error(error_text(exc))