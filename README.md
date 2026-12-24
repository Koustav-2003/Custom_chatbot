# The Anushka Project

A private chatbot that simulates a person's texting style. It is a simulation, not the real person. Streamlit provides the chat interface, FastAPI handles retrieval and Gemini requests, and SQLite stores data locally to the backend.

## Setup on Windows

In PowerShell, from this folder:

```powershell
pip install -r requirements.txt
Copy-Item .env.example .env
python make_secrets.py
```

Copy the generated `APP_PASSWORD_HASH` and `BACKEND_TOKEN` lines into `.env`. Add `GEMINI_API_KEY` to `.env`. The app defaults to `gemini-3.5-flash`; Google may route the requested model alias to a different model version. Use the password you created at the login page.

Export the WhatsApp chat without media and place the `.txt` file outside your Git repository. Import it locally, replacing the example path:

```powershell
python -m backend.import_chat "C:\Users\YourName\Downloads\chat.txt"
```

Select the numbered sender for yourself, then Anushka. Dates default to day/month/year. For month/day/year exports add `--date-order MDY`. The importer replaces existing examples but keeps chatbot history. No data is imported through the UI. A chronological split by conversation session separates the last roughly 20% of sessions as held-out examples; these are not used for retrieval. Since sessions vary in length, the proportion of examples may differ. The importer requires two sessions and five paired examples. System and media-only messages are filtered; formats that differ from common WhatsApp exports may require parser changes.

Start the backend in one PowerShell window:

```powershell
python -m uvicorn backend.app.main:app --reload
```

Start the UI in a second window in the same folder:

```powershell
python -m streamlit run frontend/app.py
```

Open the Streamlit URL, sign in, and start chatting. To clear chatbot messages, use the sidebar. To delete the entire imported dataset and chat history, stop both processes and delete `data/anushka.db` and any `data/anushka.db-wal` and `data/anushka.db-shm` files. Keep or remove your original export separately.

## Privacy

`data/anushka.db` contains actual message excerpts and style statistics, not just anonymous numbers. Protect it and any backups. The import command does not copy the original export, but it remains at the location you supplied. No actual messages or secrets belong in Git.

For each chat request, the backend sends Gemini your latest message, up to 12 recent simulated messages, computed style statistics and up to five retrieved historical examples with surrounding context. These examples can include sensitive original text. Gemini is an external service. Review the Gemini API terms and account tier before importing or sending sensitive data, and obtain the other person's permission. This project does not train a model and cannot establish what the person currently thinks or feels.

This configuration is for local use: the backend binds to localhost by default. The UI password is a basic gate, not a production-grade authentication system. Before sharing over the internet use HTTPS, a private VPN or strong external access control with rate limiting, keep the backend private, configure secret storage, persistent encrypted storage and backups, and assess the hosting provider's data handling. Streamlit and FastAPI must both receive the same `BACKEND_TOKEN` through server-side environment variables. The current project does not set up or claim a secure public deployment.

## Limitations

Lexical character-trigram retrieval may miss related topics with different wording. Style counts cannot reliably distinguish Banglish, English and Hinglish. The held-out set is stored but there is not yet an evaluation screen. Messages only persist after Gemini successfully returns a response. Basic authentication has no rate limiting or multi-factor authentication. The SQLite file is not encrypted by this project. Free provider quota, model availability and reliability are not guaranteed.
