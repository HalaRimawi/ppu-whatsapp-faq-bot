import hashlib
import hmac
import json
import os
import unittest
from unittest.mock import AsyncMock, patch
from xml.etree import ElementTree
from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator
from app import app
from faq import FALLBACK, GREETING

META = {"META_PHONE_ID": "123456", "META_TOKEN": "test-token",
        "META_VERIFY_TOKEN": "test-verify", "META_APP_SECRET": "test-secret"}


def event(text="هل يوجد ماجستير؟", phone_id="123456", message_id="test-message"):
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{
        "field": "messages", "value": {"metadata": {"phone_number_id": phone_id},
        "messages": [{"id": message_id, "from": "970500000000", "type": "text",
                      "text": {"body": text}}]}}]}]}


def signed(payload):
    raw = json.dumps(payload, ensure_ascii=False).encode()
    sig = "sha256=" + hmac.new(META["META_APP_SECRET"].encode(), raw, hashlib.sha256).hexdigest()
    return raw, {"Content-Type": "application/json", "X-Hub-Signature-256": sig}


class TestBot(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, META, clear=False)
        self.env.start()
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()

    def test_database(self):
        self.assertEqual(self.client.get("/health").json()["faq_count"], 14)
        self.assertEqual(len(self.client.get("/faqs").json()), 14)

    def test_arabic_retrieval(self):
        questions = [
            ("كيف أقدم طلب التحاق؟", "دائرة القبول"),
            ("كم رسوم الساعة؟", "الدائرة المالية"),
            ("هل يوجد ماجستير؟", "الدراسات العليا"),
            ("هل يوجد دبلوم؟", "المهن التطبيقية"),
            ("كم عدد التخصصات؟", "قائمة البرامج"),
            ("هل يوجد منح", "شؤون الطلبة"),
            ("أين تقع الجامعة؟", "الخليل"),
            ("هل يمكن التحويل من جامعة أخرى؟", "معادلة المساقات"),
            ("كيف أسجل المواد؟", "بوابة الطالب"),
            ("أرقام التواصل", "البريد الإلكتروني"),
            ("مواعيد الامتحانات", "التقويم الأكاديمي"),
            ("مكتبة الجامعة", "المكتبة"),
            ("ما هي جامعة بوليتكنك فلسطين؟", "مؤسسة تعليم"),
            ("كيف أحصل على كشف علامات؟", "كشف علامات"),
        ]
        for question, expected in questions:
            with self.subTest(question=question):
                result = self.client.post("/ask", json={"question": question})
                self.assertIn(expected, result.json()["answer"])
        self.assertEqual(self.client.post("/ask", json={"question": "شو الطقس اليوم؟"}).json()["answer"], FALLBACK)
        self.assertEqual(self.client.post("/ask", json={"question": "مرحبا"}).json()["answer"], GREETING)

    def test_meta_verification(self):
        params = {"hub.mode": "subscribe", "hub.verify_token": "test-verify", "hub.challenge": "8675309"}
        resp = self.client.get("/webhook", params=params)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.text, "8675309")
        params["hub.verify_token"] = "wrong"
        self.assertEqual(self.client.get("/webhook", params=params).status_code, 403)

    def test_meta_post(self):
        raw, headers = signed(event())
        with patch("app.send_meta_message", new_callable=AsyncMock) as send:
            self.assertEqual(self.client.post("/webhook", content=raw, headers=headers).status_code, 200)
            send.assert_awaited_once()
            self.assertIn("الدراسات العليا", send.call_args.args[1])
            self.assertEqual(send.call_args.args[0], "970500000000")
            # Duplicate event and unrelated phone must be ignored.
            self.client.post("/webhook", content=raw, headers=headers)
            other_raw, other_headers = signed(event(phone_id="999999", message_id="other"))
            self.client.post("/webhook", content=other_raw, headers=other_headers)
            send.assert_awaited_once()
            # Tampered signature must be rejected.
            headers["X-Hub-Signature-256"] = "sha256=bad"
            self.assertEqual(self.client.post("/webhook", content=raw, headers=headers).status_code, 403)

    def test_meta_status_event(self):
        payload = {"object": "whatsapp_business_account", "entry": [{"changes": [{
            "field": "messages", "value": {"metadata": {"phone_number_id": "123456"}, "statuses": [{"status": "delivered"}]}}]}]}
        raw, headers = signed(payload)
        with patch("app.send_meta_message", new_callable=AsyncMock) as send:
            self.assertEqual(self.client.post("/webhook", content=raw, headers=headers).status_code, 200)
            send.assert_not_awaited()

    def test_twilio_signed_form_xml(self):
        url = "https://example.onrender.com/whatsapp-webhook"
        data = {"Body": "هل يوجد ماجستير؟", "From": "whatsapp:+970500000000"}
        headers = {"X-Twilio-Signature": RequestValidator("test-twilio").compute_signature(url, data)}
        with patch.dict(os.environ, {"TWILIO_AUTH_TOKEN": "test-twilio", "TWILIO_WEBHOOK_URL": url}):
            response = self.client.post("/whatsapp-webhook", data=data, headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertIn("application/xml", response.headers["content-type"])
            root = ElementTree.fromstring(response.content)
            self.assertEqual(root.tag, "Response")
            self.assertIn("الدراسات العليا", root.find("Message").text)
            self.assertEqual(self.client.post("/whatsapp-webhook", data=data).status_code, 403)

    def test_meta_outgoing_payload(self):
        from app import send_meta_message
        import asyncio
        import httpx
        client_mock = AsyncMock()
        client_mock.post.return_value = httpx.Response(200, json={"messages": [{"id": "demo"}]})
        cm = AsyncMock()
        cm.__aenter__.return_value = client_mock
        with patch("app.httpx.AsyncClient", return_value=cm):
            asyncio.run(send_meta_message("970500000000", "جواب تجريبي", "123456", "test-token"))
        args, kwargs = client_mock.post.call_args
        self.assertIn("/123456/messages", args[0])
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-token")
        self.assertEqual(kwargs["json"]["messaging_product"], "whatsapp")
        self.assertEqual(kwargs["json"]["text"]["body"], "جواب تجريبي")


if __name__ == "__main__":
    unittest.main()
