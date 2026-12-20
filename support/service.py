"""Stateful support conversations with grounded-answer and handoff controls.

The store is deliberately in-process for the prototype.  The service boundary
keeps it easy to replace with Redis/Postgres in production without changing the
API contract.
"""
from __future__ import annotations
from support.context_builder import build_contextual_query, normalize_support_query
from support.guidance import (
    ACKNOWLEDGED, ACK_REPLY, CLARIFY, CLOSING_REPLY, COMPLETED,
    NO, OUTCOME, RESOLVED, YES, last_guidance, question,
    attempts, clean, course_summary, guided_result,
    next_check, suggestions,
)

from support.frustration import detect_frustration
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable
from uuid import uuid4
from database.repository import ConversationRepository
import re


AnswerProvider = Callable[..., dict[str, Any]]

SENSITIVE_PATTERNS = (
    "password", "api key", "secret key", "credit card", "card number",
    "bank account", "fraud", "data breach", "personal data", "hacked",
    "unauthorized charge", "charged twice", "double charged", "otp", "verification code",
)
HUMAN_REQUEST_PATTERNS = (
    "human", "live agent", "support agent", "representative",
    "talk to someone", "escalate", "talk to an agent", "speak to an agent",
    "real person", "speak to someone", "connect me to an agent", "need an agent",
    "want an agent", "talk to support", "speak to support",
)
FRUSTRATION_PATTERNS = (
    "frustrated", "fed up", "ridiculous", "angry", "useless",
    "still not working", "nothing works", "waste of time",
)


@dataclass
class Message:
    role: str
    content: str
    timestamp: str


@dataclass
class Escalation:
    ticket_id: str
    reason: str
    created_at: str
    handoff_summary: str


@dataclass
class Conversation:
    id: str
    user_id: str | None
    status: str = "open"
    messages: list[Message] = field(default_factory=list)
    tried_steps: list[str] = field(default_factory=list)
    issue_category: str = "general"
    summary: str = "No user issue has been described yet."
    last_confidence: float = 0.0
    escalation: Escalation | None = None
    created_at: str = field(default_factory=lambda: _now())
    updated_at: str = field(default_factory=lambda: _now())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _compact(value: str, limit: int = 180) -> str:
    value = " ".join(value.split())
    return value[:limit].rstrip() + ("…" if len(value) > limit else "")


def _normalise_step(step: str) -> str:
    return _compact(step.strip(" .:-"), 160)


class SupportService:
    def __init__(self, answer_provider: AnswerProvider | None = None) -> None:
        self._conversations = ConversationRepository()
        self._lock = RLock()
        self._answer_provider = answer_provider

    def create(
        self,
        user_id: str | None = None,
        message: str | None = None,
        tried_steps: list[str] | None = None,
    ) -> dict[str, Any]:

        conversation = Conversation(
            id=str(uuid4()),
            user_id=user_id
        )

        with self._lock:

            self._record_steps(
                conversation,
                tried_steps or []
            )

            self._conversations.save(conversation)

            if message:

                return self.add_message(
                    conversation.id,
                    message
                )

            return self._serialize(conversation)

    def get(self, conversation_id: str) -> dict[str, Any] | None:
        with self._lock:
            conversation = self._conversations.get(conversation_id)
            return self._serialize(conversation) if conversation else None

    def add_message(
        self,
        conversation_id: str,
        message: str,
        tried_steps: list[str] | None = None,
    ) -> dict[str, Any] | None:
        with self._lock:
            conversation = self._conversations.get(conversation_id)
            if not conversation:
                return None
            if conversation.status == "resolved":
                raise ValueError("This conversation is already resolved.")

            self._record_steps(conversation, tried_steps or [])
            self._record_steps(conversation, self._extract_tried_steps(message))
            self._record_steps(conversation, attempts(message))
            previous_category = conversation.issue_category
            conversation.messages.append(Message("user", message.strip(), _now()))
            # Handle explicit feedback before troubleshooting or model calls.
            failed = False
            if len(conversation.messages) > 1:
                reply = clean(message)
                prior = last_guidance(conversation)
                pending = not conversation.escalation and prior == OUTCOME
                if RESOLVED.fullmatch(reply) or (pending and YES.fullmatch(reply)):
                    self._finish(conversation, student_confirmed=True)
                    return self._reply(conversation, CLOSING_REPLY, [], False, "Resolved", "resolution")
                if not conversation.escalation:
                    if COMPLETED.fullmatch(reply):
                        return self._wait_for_student(conversation, OUTCOME)
                    if ACKNOWLEDGED.fullmatch(reply):
                        return self._wait_for_student(conversation, ACK_REPLY)
                    # A bare "no" can answer an account or payment question.
                    failed = bool(NO.fullmatch(reply) and (pending or (prior and not question(prior) and "?" not in prior)))
            conversation.issue_category = self._classify_issue(conversation)
            if previous_category == "course_access" and conversation.issue_category in ("payment", "general"):
                if (re.search(r"confirm|success|receipt|succeed|paid|pending|not sure|same account|different account|free course|still missing|^yes\b|^no\b", clean(message))
                        and not re.search(r"charged twice|deducted|dispute|debited|double payment", clean(message))):
                    conversation.issue_category = "course_access"
            # Human support owns this conversation
            if conversation.escalation:

                conversation.status = "escalated"

                conversation.updated_at = _now()

                self._refresh_summary(
                    conversation,
                    "Awaiting human agent response."
                )

                self._conversations.save(conversation)

                return self._reply(
                    conversation=conversation,
                    answer=(
                        "Your message has been added "
                        "to your support ticket."
                    ),
                    sources=[],
                    grounded=False,
                    next_action=(
                        "Awaiting human agent response."
                    )
                )
            escalation_reason = self._should_escalate(conversation, message)
            decision = None if escalation_reason else next_check(conversation, failed=failed)
            if decision and decision.reason:
                escalation_reason = decision.reason
            origin = "handoff"
            if escalation_reason:
                self._escalate(conversation, escalation_reason)
                answer = self._escalation_message(conversation)
                confidence = 0.0
                sources: list[dict[str, Any]] = []
                grounded = False
                next_action = "A human specialist will review the handoff summary and continue from the steps already attempted."
            else:
                result = (guided_result(conversation, decision) if decision
                          else self._get_grounded_answer(conversation, message))
                answer = result["answer"]
                confidence = float(result.get("confidence", 0.0))
                sources = result.get("sources", [])
                grounded = bool(result.get("grounded", bool(sources)))
                next_action = result.get("next_action") or self._next_action(result, conversation.tried_steps)

                if not grounded:
                    # Give an unclear follow-up one clarification turn. Never
                    # invent a fix or keep asking after clarification fails.
                    if (len(conversation.messages) > 1 and conversation.issue_category != "general"
                            and not any(m.role == "assistant" and m.content == CLARIFY
                                        for m in conversation.messages)):
                        return self._wait_for_student(conversation, CLARIFY)
                    reason = ("AI provider unavailable." if result.get("answer_origin") == "provider_unavailable"
                              else "The approved knowledge base did not provide a reliable answer.")
                    self._escalate(conversation, reason)
                    answer = self._escalation_message(conversation)
                    next_action = "A human specialist will review the handoff summary and continue from the steps already attempted."
                else:
                    origin = result.get("answer_origin", "unknown")
                    conversation.status = "needs_user" if "?" in answer else "in_progress"

            conversation.last_confidence = confidence
            conversation.messages.append(Message("assistant", answer, _now()))
            self._refresh_summary(conversation, next_action)
            conversation.updated_at = _now()
            self._conversations.save(conversation)
            return self._reply(conversation, answer, sources, grounded, next_action, origin)

    def escalate(self, conversation_id: str, reason: str | None = None) -> dict[str, Any] | None:
        with self._lock:
            conversation = self._conversations.get(conversation_id)
            if not conversation:
                return None
            if conversation.status == "resolved":
                return self._serialize(conversation)
            self._escalate(conversation, reason or "The customer requested a human support agent.")
            self._refresh_summary(conversation, "Human support owns the next response.")
            conversation.updated_at = _now()
            self._conversations.save(conversation)
            return self._serialize(conversation)

    def _wait_for_student(self, conversation: Conversation, text: str):
        conversation.status = "needs_user"
        conversation.messages.append(Message("assistant", text, _now()))
        conversation.updated_at = _now()
        self._refresh_summary(conversation, text if text != ACK_REPLY else "Waiting for the student to report the result.")
        self._conversations.save(conversation)
        return self._reply(conversation, text, [], False, "Awaiting result", "acknowledgement")

    def _finish(self, conversation: Conversation, *, student_confirmed: bool, note: str | None = None):
        if conversation.status == "resolved":
            return
        conversation.status = "resolved"
        if note:
            conversation.messages.append(Message("system", f"Resolution: {note.strip()}", _now()))
        if student_confirmed:
            # A student can close their own ticket without handing control back to the bot.
            role = "system" if conversation.escalation else "assistant"
            conversation.messages.append(Message(role, CLOSING_REPLY, _now()))
        self._refresh_summary(conversation, "Student confirmed resolution." if student_confirmed else "Resolved")
        conversation.updated_at = _now()
        self._conversations.save(conversation)

    def resolve(self, conversation_id: str, note: str | None = None, *, student_confirmed: bool = False) -> dict[str, Any] | None:
        with self._lock:
            conversation = self._conversations.get(conversation_id)
            if not conversation:
                return None
            self._finish(conversation, student_confirmed=student_confirmed, note=note)
            return self._serialize(conversation)

    def insights(self) -> dict[str, Any]:

        with self._lock:

            conversations = [
                c for c in self._conversations.values()
                if any(m.role == "user" for m in c.messages)
            ]

            total = len(conversations)

            resolved = [
                c for c in conversations
                if c.status == "resolved"
            ]

            escalated = [
                c for c in conversations
                if c.escalation is not None
            ]

            ai_resolved = [
                c for c in resolved
                if c.escalation is None
            ]

            human_resolved = [
                c for c in resolved
                if c.escalation is not None
            ]

            active_tickets = [
                c for c in escalated
                if c.status != "resolved"
            ]

            categories = Counter(
                c.issue_category
                for c in conversations
            )

            statuses = Counter(
                c.status
                for c in conversations
            )

            knowledge_gaps = [
                c for c in escalated
                if "knowledge base"
                in c.escalation.reason.casefold()
            ]

            gap_categories = Counter(
                c.issue_category
                for c in knowledge_gaps
            )

            frustrated_users = sum(
                1 for c in conversations
                if any(
                    detect_frustration(
                        message.content
                    )["is_frustrated"]
                    for message in c.messages
                    if message.role == "user"
                )
            )

            message_count = sum(
                len(c.messages)
                for c in conversations
            )

            attempted_steps = sum(
                len(c.tried_steps)
                for c in conversations
            )

            def percentage(count):

                if not total:
                    return 0.0

                return round(
                    count / total * 100,
                    2
                )

            return {

                "total_conversations": total,

                "total_messages": message_count,

                "resolved_conversations": len(resolved),

                "unresolved_conversations": (
                    total - len(resolved)
                ),

                "ai_resolved": len(ai_resolved),

                "human_resolved": len(human_resolved),

                "escalated_conversations": len(escalated),

                "active_tickets": len(active_tickets),

                "resolution_rate": percentage(
                    len(resolved)
                ),

                "ai_resolution_rate": percentage(
                    len(ai_resolved)
                ),

                "escalation_rate": percentage(
                    len(escalated)
                ),

                "frustrated_conversations": frustrated_users,

                "frustration_rate": percentage(
                    frustrated_users
                ),

                "total_troubleshooting_attempts": (
                    attempted_steps
                ),

                "average_messages": round(
                    message_count / total, 2
                ) if total else 0,

                "status_distribution": dict(statuses),

                "category_distribution": dict(categories),

                "knowledge_gap_count": len(
                    knowledge_gaps
                ),

                "knowledge_gap_categories": dict(
                    gap_categories
                ),

                "top_recurring_issues": [
                    {
                        "category": category,
                        "conversation_count": count,
                        "percentage": percentage(count)
                    }
                    for category, count
                    in categories.most_common(5)
                ]
            }
    def add_agent_reply(
        self,
        conversation_id: str,
        message: str
    ) -> dict[str, Any] | None:

        with self._lock:

            conversation = self._conversations.get(
                conversation_id
            )

            if not conversation:
                return None

            if conversation.status == "resolved":

                raise ValueError(
                    "Conversation is already resolved."
                )

            if not conversation.escalation:

                raise ValueError(
                    "Conversation has not been escalated."
                )

            conversation.messages.append(
                Message(
                    role="agent",
                    content=message.strip(),
                    timestamp=_now()
                )
            )

            conversation.status = "needs_user"

            conversation.updated_at = _now()

            self._refresh_summary(
                conversation,
                "Awaiting customer response to agent."
            )

            self._conversations.save(conversation)

            return self._serialize(conversation)
    def _get_grounded_answer(
        self,
        conversation: Conversation,
        message: str
    ) -> dict[str, Any]:

        provider = self._answer_provider

        if provider is None:
            from rag.pipeline import ask_rag
            provider = ask_rag

        # Exclude the current message from previous history
        previous_messages = [
            {
                "role": item.role,
                "content": item.content
            }
            for item in conversation.messages[:-1]
        ]

        # Build a context-aware search query
        retrieval_query = build_contextual_query(
            current_message=message,
            previous_messages=previous_messages
        )

        # Prepare conversation history for Gemini
        transcript = "\n".join(
            f"{item.role.title()}: {_compact(item.content, 300)}"
            for item in conversation.messages[:-1][-8:]
        )

        return provider(
            question=message,
            top_k=3,
            min_similarity=0.20,
            conversation_context=transcript,
            tried_steps=conversation.tried_steps,
            retrieval_query=retrieval_query
        )

    def _record_steps(self, conversation: Conversation, steps: list[str]) -> None:
        known = {item.casefold() for item in conversation.tried_steps}
        for raw_step in steps:
            step = _normalise_step(raw_step)
            if step and step.casefold() not in known:
                conversation.tried_steps.append(step)
                known.add(step.casefold())

       
    def _extract_tried_steps(self, message: str) -> list[str]:

        lower = message.casefold()

        actions = [
            (
                r"\b(?:checked|reviewed|identified|inspected)"
                r"\s+(?:the\s+)?idle connections?\b",
                "Checked idle connections"
            ),
            (
                r"\b(?:checked|reviewed|verified|updated|changed)"
                r"\s+(?:the\s+)?(?:database\s+)?"
                r"connection pool(?: configuration| settings| size)?\b",
                "Reviewed connection pool configuration"
            ),
            (
                r"\b(?:restarted|rebooted)\s+"
                r"(?:the\s+|my\s+)?"
                r"(?:server|service|application|system|database)\b",
                "Restarted the service"
            ),
            (
                r"\b(?:cleared|flushed)\s+"
                r"(?:the\s+|my\s+)?(?:browser\s+)?cache\b",
                "Cleared the cache"
            ),
            (
                r"\b(?:refreshed|regenerated|renewed)\s+"
                r"(?:the\s+|my\s+)?"
                r"(?:authentication\s+|jwt\s+|access\s+)?token\b",
                "Refreshed the authentication token"
            ),
            (
                r"\b(?:checked|verified|reviewed)\s+"
                r"(?:the\s+)?environment variables\b",
                "Checked environment variables"
            ),
            (
                r"\breinstalled\s+(?:the\s+)?"
                r"(?:application|app|software)\b",
                "Reinstalled the application"
            ),
            (
                r"\b(?:changed|updated|modified)\s+"
                r"(?:the\s+)?port\b",
                "Changed the port"
            ),
            (
                r"\b(?:checked|reviewed|monitored)\s+"
                r"(?:the\s+)?(?:redis\s+)?memory usage\b",
                "Checked memory usage"
            ),
            (
                r"\b(?:checked|reviewed|inspected)\s+"
                r"(?:the\s+)?(?:application\s+)?logs\b",
                "Checked application logs"
            ),
        ]

        detected_steps = []

        for pattern, label in actions:

            for match in re.finditer(pattern, lower):

                preceding_text = lower[:match.start()]

                if re.search(
                    r"\b(?:haven't|hasn't|hadn't|never|"
                    r"have not|has not|had not|not)\s+"
                    r"(?:yet\s+)?$",
                    preceding_text
                ):
                    continue

                if label not in detected_steps:
                    detected_steps.append(label)

        return detected_steps 
    
        

    def _classify_issue(
        self,
        conversation: Conversation
    ) -> str:

        categories = {

            "refund": [
                "refund", "money back",
                "return my money"
            ],

            "payment": [
                "payment", "deducted",
                "transaction", "charged",
                "double payment", "money debited"
            ],

            "certificate": [
                "certificate", "certification",
                "completion certificate"
            ],

            "internship": [
                "internship", "application status",
                "internship application"
            ],

            "assignment": [
                "assignment", "file upload",
                "upload my assignment"
            ],

            "quiz": [
                "quiz", "assessment",
                "exam", "test submission"
            ],

            "video_playback": [
                "video", "buffering",
                "playback", "lecture",
                "streaming", "freezing"
            ],

            "learning_progress": [
                "progress", "completed lessons",
                "showing incomplete",
                "show incomplete"
            ],

            "login": [
                "login", "log in", "sign in", "sign-in", "signin",
                "sign into", "password",
                "account recovery"
            ],

            "course_access": [
                "course", "enrollment",
                "enrolment", "purchased",
                "enrolled", "my courses"
            ],

            "cache_connection": [
                "redis", "eviction",
                "memory limit"
            ],

            "database_connectivity": [
                "database", "postgres",
                "connection pool"
            ],

            "authentication": [
                "jwt", "token",
                "authentication", "unauthorized"
            ],

            "server_configuration": [
                "internal server error",
                "environment variable"
            ],

            "deployment": [
                "docker", "container"
            ],

            "performance": [
                "cpu", "high cpu",
                "slow performance"
            ]
        }

        user_messages = [
            normalize_support_query(item.content).casefold()
            for item in conversation.messages
            if item.role == "user"
        ]

        for text in reversed(user_messages):
            if (re.search(r"\b(?:course|courses|classes|enroll?ment|class)\b", text)
                    and re.search(r"missing|find|see|enrolled|enroled|showing|purchased|bought|inaccessible", text)
                    and not re.search(r"refund|certificate|quiz|progress|assignment|video|lecture|deducted|charged|subscription", text)):
                return "course_access"

            for category, keywords in categories.items():

                if any(
                    re.search(
                        rf"\b{re.escape(keyword)}\b",
                        text
                    )
                    for keyword in keywords
                ):
                    return category

        return "general"

    def _should_escalate(
        self,
        conversation: Conversation,
        message: str
    ) -> str | None:

        lower = message.casefold()

        frustration = detect_frustration(message)

        # Sensitive information
        if any(
            pattern in lower
            for pattern in SENSITIVE_PATTERNS
        ):
            return (
                "This issue may involve sensitive "
                "account or payment information."
            )

        # Explicit human support request
        if any(pattern in lower for pattern in HUMAN_REQUEST_PATTERNS) or re.fullmatch(
            r"(?:agent|person|support)(?: please)?[!. ]*", lower.strip()
        ):
            return (
                "The customer requested a human support agent."
            )

        if conversation.issue_category == "refund":
            return "Refund eligibility and payment records require human verification."
        if conversation.issue_category == "payment" and re.search(
            r"deducted|debited|failed|charged|missing|not activated|taken|dispute", lower
        ):
            return "A specialist needs to verify the transaction. Please do not pay twice or share card details."
        if conversation.issue_category == "quiz" and re.search(r"incorrectly recorded|wrong attempt|attempt counted", lower):
            return "A specialist needs to check how the assessment attempt was recorded."

        # Frustration changes the tone. A count alone cannot exhaust a guide.
        if frustration["recommend_escalation"] and conversation.issue_category in ("general", "payment"):
            return (
                "High customer frustration detected. "
                f"Frustration score: {frustration['score']}. "
                "Human intervention recommended."
            )

        return None
    def _next_action(self, result: dict[str, Any], tried_steps: list[str]) -> str:
        source_text = result.get("answer", "")
        # Prefer the model's documented action without attempting to infer an
        # ungrounded fix.  The fallback answer uses this exact phrase as well.
        match = re.search(r"(?:documented )?next action is:\s*(.+?)(?:\s*\[Source|$)", source_text, re.I | re.S)
        if match:
            candidate = _compact(match.group(1))
            if not any(candidate.casefold() in step.casefold() for step in tried_steps):
                return candidate
        return "Follow the approved guidance in the grounded response; do not repeat the steps recorded above."

    def _escalate(self, conversation: Conversation, reason: str) -> None:
        if not conversation.escalation:
            conversation.escalation = Escalation(
                ticket_id=f"TS-{uuid4().hex[:8].upper()}",
                reason=reason,
                created_at=_now(),
                handoff_summary="",
            )
        conversation.status = "escalated"

    def _refresh_summary(self, conversation: Conversation, next_action: str) -> None:
        user_messages = [item.content for item in conversation.messages if item.role == "user"]
        issue = _compact(user_messages[0]) if user_messages else "No issue provided"
        steps = "; ".join(conversation.tried_steps) or "No steps recorded"
        summary = (
            f"Category: {conversation.issue_category}. Customer reports: {issue}. "
            f"Tried without resolution: {steps}. Next action: {next_action}"
        )
        if conversation.issue_category == "course_access" and not (
            conversation.escalation and "sensitive" in conversation.escalation.reason
        ):
            facts = course_summary(conversation)
            if facts:
                summary += " Student reports: " + facts + "."
        if conversation.escalation:
            summary += " Handoff reason: " + conversation.escalation.reason
            conversation.escalation.handoff_summary = summary
        conversation.summary = summary

    def _escalation_message(
        self,
        conversation: Conversation
    ) -> str:

        assert conversation.escalation

        ticket_id = conversation.escalation.ticket_id

        reason = conversation.escalation.reason.casefold()

        if "frustrat" in reason or (conversation.messages and detect_frustration(conversation.messages[-1].content)["is_frustrated"]):

            response = (
                "I understand how frustrating this must be, "
                "especially after everything you've already tried. "
            )

        else:

            response = (
                "Thank you for sharing these details. "
            )

        if conversation.tried_steps:

            steps = "\n".join(
                f"- {step}"
                for step in conversation.tried_steps
            )

            response += (
                "\n\nI've recorded the steps you've already tried:"
                f"\n{steps}\n\n"
                "You won't need to repeat these steps. "
            )

        if reason.startswith(("enrollment verification", "a specialist", "the course", "the certificate",
                              "self-service", "playback", "refund eligibility", "an agent")):
            response += conversation.escalation.reason + " "
        response += (
            "I've prepared your conversation for human support "
            "with the available context."
            f"\n\nTicket ID: {ticket_id}"
        )

        return response
    def _reply(
        self,
        conversation: Conversation,
        answer: str,
        sources: list[dict[str, Any]],
        grounded: bool,
        next_action: str,
        answer_origin: str = "handoff",
    ) -> dict[str, Any]:
        payload = self._serialize(conversation)
        payload.update({
            "answer": answer,
            "answer_origin": answer_origin,
            "sources": sources,
            "grounded": grounded,
            "confidence": conversation.last_confidence,
            "next_action": next_action,
            "should_escalate": conversation.status == "escalated",
        })
        return payload

    def _serialize(self, conversation: Conversation) -> dict[str, Any]:
        payload = asdict(conversation)
        payload["quick_replies"] = suggestions(conversation)
        if conversation.escalation:
            payload["escalation"] = asdict(conversation.escalation)
        return payload
