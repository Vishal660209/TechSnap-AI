"""Offline checks against the real conversation service and a disposable SQLite DB."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import connection
from support.service import SupportService


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        for change in [patch.dict(os.environ, {"DB_BACKEND":"sqlite"}),
                       patch.object(connection, "DB_PATH", Path(work.name)/"test.db")]:
            change.start()
            self.addCleanup(change.stop)
        self.bot = SupportService(answer_provider=self.rag)
        self.generic = ["Signed out and back in", "Refreshed the page", "Checked internet connection"]

    def rag(self, **kwargs):
        self.fail("Unexpected RAG call for this guided case: " + kwargs["question"])

    def send(self, c, message, steps=None):
        return self.bot.add_message(c["id"], message, steps)

    def test_exact_report(self):
        c = self.bot.create(message="I can’t find a course I enrolled in.")
        self.assertFalse(c["should_escalate"])
        c = self.send(c, "cant see the enrolled classes", self.generic)
        self.assertFalse(c["should_escalate"])
        self.assertIn("same account", c["answer"])
        self.assertEqual(set(c["tried_steps"]), set(self.generic))
        self.assertIn("Yes, same account", c["quick_replies"])
        self.bot = SupportService(answer_provider=self.rag)
        c = self.send(c, "yes")
        self.assertIn("payment confirmation", c["answer"])
        self.assertNotIn("same account", c["answer"])
        c = self.send(c, "Payment succeeded")
        self.assertTrue(c["should_escalate"])
        self.assertIn("verification", c["answer"])
        self.assertIn("Payment: confirmed", c["escalation"]["handoff_summary"])
        self.assertIn("Enrollment account: same", c["summary"])
        ticket = c["escalation"]["ticket_id"]
        self.assertEqual(ticket, self.send(c, "Anyone there?")["escalation"]["ticket_id"])

    def test_different_account_is_solvable(self):
        c = self.bot.create(message="My course is missing", tried_steps=self.generic)
        c = self.send(c, "No, different account")
        self.assertIn("Sign in with the account", c["answer"])
        c = self.send(c, "That worked!")
        self.assertEqual("resolved", c["status"])
        self.assertIsNone(c["escalation"])
        self.assertEqual(1,self.bot.insights()["ai_resolved"])

    def test_combined_confirmation(self):
        c = self.bot.create(message="My enrolled course is missing.", tried_steps=self.generic)
        c = self.send(c, "Yes, payment was successful and I'm using the same account.")
        self.assertTrue(c["should_escalate"])
        self.assertIn("verification",c["answer"])

    def test_previous_fixes_and_frustration(self):
        c = self.bot.create(message="My lecture keeps buffering. I already lowered the quality, cleared the cache and switched browsers. Nothing works. I am getting frustrated.")
        self.assertIn("sorry", c["answer"])
        self.assertIn("internet", c["answer"])
        self.assertFalse(c["should_escalate"])
        c = self.send(c, "I checked the connection. Still stuck")
        self.assertIn("extensions", c["answer"])
        c = self.send(c, "I disabled the extensions. Still not working")
        self.assertTrue(c["should_escalate"])

    def test_no_repeat_for_negative_statements(self):
        c = self.bot.create(message="My lecture keeps buffering. I haven't checked my internet or lowered the quality yet.",tried_steps=["Cleared the cache"])
        self.assertIn("internet", c["answer"])
        self.assertNotIn("Checked internet connection", c["tried_steps"])

    def test_sensitive_human_and_unsupported(self):
        for text in ["I need a human agent", "My card number was stolen", "Please refund my course", "My account was hacked", "I was charged twice"]:
            self.assertTrue(self.bot.create(message=text)["should_escalate"])
        service = SupportService(answer_provider=lambda **kw: dict(grounded=False,answer="Insufficient evidence"))
        self.assertTrue(service.create(message="Where is the moon?")["should_escalate"])

    def test_no_shortcut_for_ordinary_rag(self):
        called=[]
        def answer(**kw):
            called.append(kw)
            return dict(grounded=True,answer="See the completion guide [Source 1].",answer_origin="gemini")
        c = SupportService(answer_provider=answer).create(message="Where is my completion certificate?")
        self.assertTrue(called)
        self.assertEqual(c["answer_origin"], "gemini")

    def test_generic_steps_dont_prove_failed_login(self):
        c=self.bot.create(message="I can't login", tried_steps=self.generic)
        self.assertFalse(c["should_escalate"])
        self.assertIn("registered email",c["answer"])
        c=self.send(c,"Still stuck")
        self.assertIn("sign-in method",c["answer"])

    def test_certificate_exhausted(self):
        c=self.bot.create(message="My certificate is missing",tried_steps=["Checked lesson progress","Checked assessment status"])
        self.assertTrue(c["should_escalate"])

    def test_routes_and_persistence(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from api import support
        app = FastAPI()
        app.include_router(support.router)
        with patch.object(support,"service",self.bot), TestClient(app) as client:
            path = "/support/conversations"
            start = client.post(path,json={"message":"I can’t find a course I enrolled in."})
            self.assertEqual(201,start.status_code)
            path += "/" + start.json()["id"]
            def post(message,steps=None):
                response = client.post(path+"/messages",json={"message":message,"tried_steps":steps or []})
                self.assertEqual(200,response.status_code)
                return response.json()
            check = post("cant see the enrolled classes",self.generic)
            self.assertIn("same account", check["answer"])
            self.assertIn("enrollment",check["sources"][0]["excerpt"])
            self.assertEqual(check["quick_replies"],client.get(path).json()["quick_replies"])
            switch = post("Different account")
            self.assertIn("Sign in with",switch["answer"])
            result=client.post(path+"/resolve",json={"resolution_note":"Student confirmed resolution."})
            self.assertEqual("resolved",result.json()["status"])
            self.assertIsNone(result.json()["escalation"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
