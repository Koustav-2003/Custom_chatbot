import hmac
import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from . import database, gemini, retrieval

app = FastAPI(title="The Anushka Project", docs_url=None, redoc_url=None, openapi_url=None)

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=4000)

def authorize(token):
    expected = os.getenv("BACKEND_TOKEN", "")
    if len(expected) < 32 or not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Backend authentication failed.")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/history")
def get_history(x_app_token: str = Header(default="")):
    authorize(x_app_token)
    return {"messages": database.history()}

@app.post("/chat")
def chat(body: Message, x_app_token: str = Header(default="")):
    authorize(x_app_token)
    message = body.text.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    dataset = database.load_dataset()
    if not dataset:
        raise HTTPException(status_code=400, detail="No chat data imported. Run the import command first.")
    examples, profile = dataset
    old = database.history()
    recent = [{"role": x["role"], "message": [x["text"]]} for x in old[-12:]]
    try:
        replies, model = gemini.generate(os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_MODEL", "gemini-3.5-flash"), message, retrieval.retrieve(examples, message), profile, recent)
    except gemini.GeminiError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    database.save_exchange(message, replies)
    return {"messages": replies, "model": model}

@app.delete("/history")
def delete_history(x_app_token: str = Header(default="")):
    authorize(x_app_token)
    database.clear_history()
    return {"ok": True}
