"""Assignment 16: Meta Cloud API (video) and Twilio TwiML (textbook)."""
from contextlib import asynccontextmanager
import hashlib
import hmac
import json
import logging
import os

import httpx
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse
from faq import init_db, get_faqs, build_faq_index, reply_to, DB_PATH

logger = logging.getLogger("uvicorn.error")


def meta_settings():
    return {name: os.getenv(name, "").strip() for name in (
        "META_PHONE_ID", "META_TOKEN", "META_VERIFY_TOKEN", "META_APP_SECRET")}


@asynccontextmanager
async def lifespan(app):
    init_db()
    rows = get_faqs()
    app.state.index = build_faq_index(rows)
    app.state.count = len(rows)
    app.state.seen = set()
    logger.info("SQLite loaded %s FAQs; Whoosh index ready", len(rows))
    yield


app = FastAPI(title="PPU WhatsApp FAQ Bot", version="1.0", lifespan=lifespan)


@app.get("/")
def home():
    return {"project": "Assignment 16 — PPU WhatsApp FAQ Bot",
            "database": "SQLite", "search": "Whoosh", "meta_webhook": "/webhook",
            "twilio_webhook": "/whatsapp-webhook", "health": "/health",
            "faq_list": "/faqs", "local_test": "/docs"}


@app.get("/health")
def health():
    config = meta_settings()
    return {"status": "ok", "database": "SQLite", "faq_count": app.state.count,
            "search": "Whoosh", "meta_configured": all(config.values()),
            "twilio_configured": bool(os.getenv("TWILIO_AUTH_TOKEN") and
                                      os.getenv("TWILIO_WEBHOOK_URL"))}


@app.get("/faqs")
def faqs():
    return [{"id": i, "question": q, "answer": a} for i, q, a, _ in get_faqs(DB_PATH)]


class Question(BaseModel):
    question: str


@app.post("/ask")
def ask(data: Question):
    """Local/API test only; does not contact WhatsApp."""
    return {"answer": reply_to(data.question, app.state.index)}


@app.get("/webhook")
def verify_webhook(request: Request):
    params = request.query_params
    expected = meta_settings()["META_VERIFY_TOKEN"]
    if (expected and params.get("hub.mode") == "subscribe"
            and hmac.compare_digest(params.get("hub.verify_token", ""), expected)
            and params.get("hub.challenge") is not None):
        return PlainTextResponse(params["hub.challenge"])
    raise HTTPException(403, "Invalid webhook verification token")


async def send_meta_message(to: str, answer: str, phone_id: str, token: str):
    version = os.getenv("META_GRAPH_VERSION", "v25.0").strip()
    url = f"https://graph.facebook.com/{version}/{phone_id}/messages"
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(url,
            headers={"Authorization": f"Bearer {token}"},
            json={"messaging_product": "whatsapp", "recipient_type": "individual",
                  "to": to, "type": "text", "text": {"body": answer}})
        if response.is_error:
            # Log only the Graph error code, never tokens, numbers or full payloads.
            try:
                error_code = response.json().get("error", {}).get("code")
            except ValueError:
                error_code = None
            logger.error("Meta API error: HTTP %s Graph code %s", response.status_code, error_code)
            raise HTTPException(502, "Meta send failed; inspect Render logs")
        logger.info("Meta accepted outgoing WhatsApp reply")


@app.post("/webhook")
async def receive_meta(request: Request):
    config = meta_settings()
    if not all(config.values()):
        raise HTTPException(503, "Meta configuration incomplete")
    raw = await request.body()
    signature = "sha256=" + hmac.new(config["META_APP_SECRET"].encode(),
                                      raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, request.headers.get("X-Hub-Signature-256", "")):
        raise HTTPException(403, "Invalid Meta signature")
    try:
        payload = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "Invalid JSON")
    if payload.get("object") != "whatsapp_business_account":
        return {"status": "ignored"}
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue
            value = change.get("value", {})
            if str(value.get("metadata", {}).get("phone_number_id")) != config["META_PHONE_ID"]:
                continue
            for message in value.get("messages", []):
                message_id = message.get("id")
                if message_id and message_id in app.state.seen:
                    continue
                sender = message.get("from")
                if not sender:
                    continue
                question = message.get("text", {}).get("body", "")
                answer = (reply_to(question, app.state.index) if message.get("type") == "text"
                          else "من فضلك أرسل سؤالك كرسالة نصية.")
                logger.info("Meta inbound message received; FAQ lookup completed")
                await send_meta_message(sender, answer, config["META_PHONE_ID"], config["META_TOKEN"])
                if message_id:
                    # Bounded cache prevents duplicate replies to repeated event IDs.
                    if len(app.state.seen) >= 2000:
                        app.state.seen.clear()
                    app.state.seen.add(message_id)
    return {"status": "ok"}


@app.post("/whatsapp-webhook")
async def receive_twilio(request: Request, Body: str = Form(...), From: str = Form(...)):
    """Optional textbook route: real Twilio form -> valid TwiML."""
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    webhook_url = os.getenv("TWILIO_WEBHOOK_URL", "").strip()
    if auth_token and webhook_url:
        form = await request.form()
        signature = request.headers.get("X-Twilio-Signature", "")
        if not RequestValidator(auth_token).validate(webhook_url, form, signature):
            raise HTTPException(403, "Invalid Twilio signature")
    elif os.getenv("RENDER") or auth_token or webhook_url:
        raise HTTPException(503, "Twilio is not configured")
    if not From.startswith("whatsapp:"):
        raise HTTPException(400, "Expected WhatsApp sender")
    twiml = MessagingResponse()
    twiml.message(reply_to(Body, app.state.index))
    return Response(str(twiml), media_type="application/xml")
