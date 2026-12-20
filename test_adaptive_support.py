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

    def test_solved_closes_playback_chat_without_another_step(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from api import support
        from unittest.mock import Mock
        provider = Mock(return_value=dict(answer="Please check your internet connectivity. [Source 1]",
                                         grounded=True, answer_origin="gemini"))
        app = FastAPI()
        app.include_router(support.router)
        with patch.object(support, "service", SupportService(answer_provider=provider)), TestClient(app) as client:
            base = "/support/conversations"
            start = client.post(base, json={"message":"My lecture keeps buffering."}).json()
            path = base + "/" + start["id"]
            def send(msg):
                return client.post(path + "/messages", json={"message":msg})
            step = send("still cant play it").json()
            self.assertIn("video quality", step["answer"])
            ack = send("oakyy").json()
            self.assertEqual(ack["answer_origin"], "acknowledgement")
            self.assertEqual(ack["tried_steps"], step["tried_steps"])
            self.assertNotIn("browser", ack["answer"])
            final = send("solved").json()
            self.assertEqual(final["status"], "resolved")
            self.assertEqual(final["answer_origin"], "resolution")
            self.assertTrue(final["answer"].startswith("Thank you"))
            self.assertEqual(final["sources"], [])
            self.assertEqual(final["quick_replies"], [])
            self.assertFalse(final["should_escalate"])
            self.assertIsNone(final["escalation"])
            self.assertEqual(provider.call_count, 1)
            self.assertEqual(send("anything else?").status_code, 409)
            self.assertEqual(client.post(path + "/escalate",json={}).json()["status"],"resolved")
            self.assertEqual(client.post(path + "/resolve",json={}).json()["messages"], final["messages"])
            saved = SupportService().get(start["id"])
            self.assertEqual(saved["status"], "resolved")
            self.assertEqual(saved["messages"][-1]["content"],final["answer"])
            self.assertEqual(self.bot.insights()["ai_resolved"], 1)

    def test_resolution_phrases_are_unambiguous(self):
        from support.guidance import RESOLVED, clean
        for text in ("solved", "SOLVED!!", "it's solved now", "Thanks, issue solved!", "problem solved",
                     "It’s working now", "Yes, resolved", "that worked", "fixed", "solved thanks"):
            self.assertTrue(RESOLVED.fullmatch(clean(text)), text)
        for text in ("Not solved", "it isn't solved", "solved?", "still not solved", "unsolved",
                     "solved but the other lecture is broken", "okay", "thanks", "can it be solved?"):
            self.assertFalse(RESOLVED.fullmatch(clean(text)), text)
        c = self.bot.create(message="My video keeps buffering",tried_steps=self.generic)
        c = self.send(c,"not solved")
        self.assertNotEqual(c["status"],"resolved")
        self.assertIn("browser",c["answer"])

    def test_acknowledgement_keeps_question_context(self):
        c = self.bot.create(message="I can't find my course",tried_steps=self.generic)
        for text in ("okay", "ok", "oakyy", "thanks"):
            ack = self.send(c,text)
            self.assertEqual(ack["quick_replies"],c["quick_replies"])
            self.assertEqual(ack["status"],"needs_user")
        result = self.send(c,"yes")
        self.assertIn("Enrollment account: same",result["summary"])
        self.assertIn("Is the course still missing",result["answer"])

    def test_student_closes_ticket_without_ai_takeover(self):
        c = self.bot.create(message="I need a human agent")
        result = self.send(c, "solved")
        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["messages"][-1]["role"], "system")
        self.assertIn("Thank you",result["answer"])
        self.assertEqual(result["escalation"]["ticket_id"], c["escalation"]["ticket_id"])
        self.assertEqual(self.bot.insights()["active_tickets"],0)

    def assignment(self):
        from unittest.mock import Mock
        provider = Mock(side_effect=[dict(
            answer="Please check the required file format displayed on the assignment page to ensure PDFs are accepted. [Source 1]",
            grounded=True, answer_origin="gemini")])
        c = SupportService(answer_provider=provider).create(message="My assignment PDF won't upload")
        # All subsequent turns use a fresh instance that rejects any model call.
        self.assertEqual(provider.call_count, 1)
        return c

    def test_exact_pdf_transcript(self):
        for done in ["okayy done", "okayyy and done", "done", "OK, done!", "done ✅", "I've done it"]:
            c = self.send(self.assignment(), done)
            self.assertIsNone(c["escalation"])
            self.assertEqual(c["status"], "needs_user")
            self.assertEqual(c["answer"], "Did that fix the issue?")
            self.assertEqual(self.bot.get(c["id"])["quick_replies"], ["Yes, solved", "Still stuck"])
            self.assertEqual(c["tried_steps"], [])
            c = self.send(c, "no its solved")
            self.assertEqual(c["status"], "resolved")
            self.assertTrue(c["answer"].startswith("Thank you"))
            self.assertEqual(c["quick_replies"], [])
            self.assertIsNone(c["escalation"])
        self.assertEqual(self.bot.insights()["active_tickets"],0)

    def test_done_waits_for_result_and_no_advances(self):
        for negative in ["no", "no it didn't", "no its not solved", "Still stuck", "not solved"]:
            c = self.send(self.assignment(), "okayyy")
            self.assertEqual(c["answer_origin"], "acknowledgement")
            c = self.send(c, "done")
            c = self.send(c, negative)
            self.assertIn("file size", c["answer"])
            self.assertNotIn("format", c["answer"])
            self.assertIsNone(c["escalation"])
            c = self.send(c, "done")
            c = self.send(c, "okay")
            self.assertEqual(self.send(c, "yes")["status"], "resolved")

    def test_close_existing_ticket_with_correction(self):
        for reply in ["no its solved", "No, it’s solved!", "no bro its fixed", "no it is solved now"]:
            c = self.bot.create(message="I need a human agent")
            ticket = c["escalation"]["ticket_id"]
            for msg in ["okayy done", "yes", "no it's not solved", "no solved", "solved?"]:
                c = self.send(c, msg)
                self.assertEqual(c["status"], "escalated")
                self.assertEqual(c["messages"][-1]["role"], "user")
            c = self.send(c, reply)
            self.assertEqual(c["status"], "resolved")
            self.assertEqual(c["escalation"]["ticket_id"], ticket)
            self.assertEqual(c["messages"][-1]["role"], "system")
            self.assertEqual(self.bot.insights()["active_tickets"], 0)

    def test_unclear_followup_clarifies_once(self):
        c = self.assignment()
        service = SupportService(answer_provider=lambda **kw: dict(grounded=False, answer="Insufficient evidence"))
        c = service.add_message(c["id"], "hmm weird")
        self.assertIn("What happened",c["answer"])
        self.assertFalse(c["should_escalate"])
        c = service.add_message(c["id"], "strange screen")
        self.assertTrue(c["should_escalate"])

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
            self.assertIn("Thank you",result.json()["messages"][-1]["content"])
            self.assertIsNone(result.json()["escalation"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
