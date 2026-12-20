"""Test real retrieval, a stub model, and an isolated conversation store."""
import os
from unittest.mock import patch

os.environ["LIGHTWEIGHT_MODE"] = "1"
from rag.pipeline import ask_rag
from support.context_builder import SIGN_IN_QUERY, normalize_support_query
from support.service import SupportService


def test_login_flow():
    phrases = ("hi i cna tlogin", "i cant login", "I can't log in!",
               "I cannot sign in to my student account.", "can't login")
    for phrase in phrases:
        assert normalize_support_query(phrase) == SIGN_IN_QUERY, phrase
    for other in ("I can login", "Where is my completion certificate?",
                  "I can't login, I already checked my email", "I need a human"):
        assert normalize_support_query(other) == other
    with patch("support.service.ConversationRepository") as repository:
        store = {}
        repository.return_value.save.side_effect = lambda c: store.update({c.id: c})
        repository.return_value.get.side_effect = store.get
        service = SupportService()
        with patch("rag.pipeline.generate_answer", return_value="Verify the registered email address. [Source 1]") as model:
            chat = service.create(message=phrases[0])
            assert chat["grounded"] and chat["issue_category"] == "login"
            assert chat["answer_origin"] == "gemini"
            assert not chat["should_escalate"] and chat["messages"][0]["content"] == phrases[0]
            assert chat["sources"][0]["file"] == "demo_login.txt"
            assert SIGN_IN_QUERY in model.call_args.args[0]
            print("Typo matched login guide:", chat["confidence"])
            model.return_value = "Review course completion progress. [Source 1]"
            cert = service.create(message="Where is my completion certificate?")
            assert cert["sources"][0]["file"] == "demo_certificate.txt"
            assert "certificate" in model.call_args.args[0].lower()
            model.reset_mock()
            ticket = service.create(message="I need a human")
            later = service.add_message(ticket["id"], phrases[1])
            assert later["escalation"]["ticket_id"] == ticket["escalation"]["ticket_id"]
            assert later["messages"][-1]["role"] == "user"
            assert later["answer_origin"] == "handoff"
            assert service.create(message="My card number is sensitive")["should_escalate"]
            model.assert_not_called()
    with patch("rag.pipeline.generate_answer", return_value="Unsupported answer with no citation"):
        fallback = ask_rag(phrases[2])
        assert fallback["grounded"] and "registered email address" in fallback["answer"]
        assert not ask_rag(phrases[2],tried_steps=["Checked registered email address"])["grounded"]
        assert not ask_rag(phrases[1],min_similarity=1.0)["grounded"]
        assert not ask_rag("What is the capital of France?")["grounded"]
    with patch("rag.pipeline.generate_answer", side_effect=RuntimeError("Unavailable")):
        assert ask_rag(phrases[0])["grounded"]
        cert = ask_rag("Where is my completion certificate?")
        assert cert["grounded"] and cert["answer_origin"] == "guide"
        assert "manual verification" in cert["answer"]
        assert not ask_rag("Where is my completion certificate?", conversation_context="I checked already.")["grounded"]
        assert not ask_rag("Can you issue my certificate today?")["grounded"]
    print("PASS: login variants, certificate retrieval, human ownership, validation and fallback")


if __name__ == "__main__":
    test_login_flow()
