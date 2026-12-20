"""Small, auditable branches for common troubleshooting follow-ups.

Conversation messages are the durable record. Reconstruct short answers from the
question immediately before them, never from unrelated turns or assistant claims.
"""
from dataclasses import dataclass
import re

from student_knowledge import ARTICLES, CHECKLISTS
from support.frustration import detect_frustration


@dataclass(frozen=True)
class Decision:
    text: str = ""
    topic: str = ""
    reason: str = ""


ACCOUNT = "Are you signed in with the same account you used to enroll?"
PAYMENT = "Did you receive a successful payment confirmation for this course?"
SWITCH = "Sign in with the account you used to enroll, then open your enrolled courses. Does the course appear there?"
LIST = "Open your enrolled courses. Is the course still missing there?"
OPTIONS = {
    ACCOUNT: ["Yes, same account", "Different account", "I'm not sure"],
    PAYMENT: ["Payment succeeded", "No confirmation", "Free course"],
    SWITCH: ["It's still missing", "I can't sign in"],
    LIST: ["Yes, still missing"],
}
STUCK = re.compile(
    r"\b(still|already|tried|didn'?t work|doesn'?t work|nothing works|"
    r"no change|no luck|not working|same issue|what else|what next|"
    r"no improvement|not fixed|not resolved|not solved|unsolved|unresolved|won'?t work|no help)\b", re.I
)
# Only match an entire confirmation. "Not solved", "solved?" and
# "solved, but the video is still freezing" must leave the chat open.
RESOLVED = re.compile(
    r"(?:(?:no+|nope)[, !.]+(?:bro[, !.]+)?(?=(?:it|that|this|the|my|issue|problem)\b|its\b))?"
    r"(?:(?:yes+|yeah|thanks?|thank you|great|ok+(?:ay+|y+)?|done|bro)[, !.]+){0,3}"
    r"(?:(?:it|that|this|it's|its|(?:(?:the|my) )?(?:issue|problem)) )?"
    r"(?:(?:(?:is|has been) )?(?:solved|resolved|fixed)|worked|works now|it works|"
    r"(?:(?:is|started) )?working now|i can see (?:it|the course) now|i found it)"
    r"(?:[, !.]+now)?(?:[, !.]+(?:thanks|thank you|thx))?[!. ]*(?:✅|👍)?", re.I
)
ACK = r"(?:o+k+(?:a+y+|y+)?|oak+y+|alright|got it|thanks+|thank you|thx|sure|i'll try (?:it|that))"
ACKNOWLEDGED = re.compile(ACK + r"(?:[, !.]+" + ACK + r")?[!,. ]*(?:✅|👍)?|👍", re.I)
COMPLETED = re.compile(
    r"(?:" + ACK + r"[, !.]+(?:and )?)?"
    r"(?:(?:i(?: have|'ve)? )?(?:already )?(?:done+|did|tried|checked|finished|completed)(?: (?:it|that|this|the step))?|all done)"
    r"(?:[, !.]+(?:thanks|thank you))?[!,. ]*(?:✅|👍)?", re.I
)
OUTCOME = "Did that fix the issue?"
CLARIFY = "What happened when you tried that? Tell me what you see now, including any error message."
YES = re.compile(r"(?:yes+|yeah+|yep+|yup+|it did)(?:[, !.]+(?:thanks|thank you))?[!,. ]*", re.I)
NO = re.compile(r"(?:no+|nope|nah)(?:[, !.]+(?:it )?(?:didn'?t|did not)(?: work)?)?[!,. ]*|(?:it )?(?:didn'?t|did not)(?: work)?[!,. ]*", re.I)
ACK_REPLY = "Take your time. Let me know how it goes."
CLOSING_REPLY = "Thank you for letting me know! I’m glad it’s working now. I’ve marked this issue as resolved."


def clean(s):
    return " ".join(s.lower().replace("’", "'").split())


def question(text):
    return next((q for q in OPTIONS if q in text), None)


def suggestions(c):
    if c.escalation or c.status == "resolved" or not c.messages:
        return []
    msg = last_guidance(c)
    if msg == OUTCOME:
        return ["Yes, solved", "Still stuck"]
    return OPTIONS.get(question(msg), [])


def last_guidance(c):
    return next((m.content for m in reversed(c.messages)
                 if m.role == "assistant" and m.content != ACK_REPLY), "")


def course_facts(c):
    account = payment = None
    missing = switched = False
    asked = set()
    previous = None
    for m in c.messages:
        if m.role == "assistant":
            if m.content == ACK_REPLY:
                continue
            if m.content in (OUTCOME, CLARIFY):
                # The next yes/no describes the result, not account/payment facts.
                previous = OUTCOME if m.content == OUTCOME else None
                continue
            previous = question(m.content)
            if previous:
                asked.add(previous)
            continue
        if m.role != "user":
            continue
        s = clean(m.content)
        if ACKNOWLEDGED.fullmatch(s) or COMPLETED.fullmatch(s):
            continue
        yes = bool(re.match(r"^(?:yes|yeah|yep|yup|correct|i did|i am)\b", s))
        no = bool(re.match(r"^(?:no|nope|i didn't|i did not)\b", s))
        if previous == OUTCOME and (NO.fullmatch(s) or STUCK.search(s)):
            missing = True
            if SWITCH in asked:
                switched = True
        if re.search(r"\b(?:different|wrong|another|not (?:using )?(?:the )?same) (?:email|account)\b", s):
            account = "different"
        elif re.search(r"\b(?:same|correct|original|right) (?:student |purchase )?(?:email|account)\b", s) and not re.search(r"not sure|don't know|might be", s):
            account = "same"
        elif previous == ACCOUNT:
            if yes:
                account = "same"
            elif no:
                account = "different"
            elif "not sure" in s or "don't know" in s:
                account = "unsure"
        if re.search(r"\bfree (?:course|class)|\bit (?:is|was) free\b", s):
            payment = "free"
        elif re.search(r"\b(?:no confirmation|not (?:received|successful|paid|confirmed)|"
                       r"(?:didn't|did not|haven't|never) (?:receive|get)|payment (?:failed|pending|is pending))\b", s):
            payment = "unconfirmed"
        elif re.search(r"\b(?:payment (?:was |is |has been )?(?:success|successful|confirmed|succeeded|completed|went through)|"
                       r"received (?:a |the )?(?:payment )?(?:receipt|confirmation)|paid successfully|"
                       r"got (?:a |the )?(?:payment )?(?:receipt|confirmation)|successful payment)\b", s):
            payment = "confirmed"
        elif previous == PAYMENT:
            if yes:
                payment = "confirmed"
            elif no or "not sure" in s:
                payment = "unconfirmed"
        if re.search(r"(?:can't|cant|cannot|couldn't|missing|not (?:there|showing)|"
                     r"checked|reviewed|not in).{0,48}\benrolled (?:classes|courses|list)", s) or \
                re.search(r"enrolled (?:classes|courses).{0,35}(?:empty|missing|not showing)", s):
            missing = True
        if previous == LIST and (yes or STUCK.search(s)):
            missing = True
        if previous == SWITCH and (no or STUCK.search(s) or "missing" in s):
            switched = missing = True
        previous = None
    for item in c.tried_steps:
        s = clean(item)
        if re.search(r"verified (?:the )?(?:same|purchase|enrollment) account", s):
            account = account or "same"
        if "checked enrolled courses" in s or "reviewed enrolled courses" in s:
            missing = True
        if "confirmed successful payment" in s:
            payment = payment or "confirmed"
    return account, payment, missing, switched, asked


def course_summary(c):
    a, p, missing, _, _ = course_facts(c)
    facts = []
    if a:
        facts.append("Enrollment account: " + a)
    if p:
        facts.append("Payment: " + p)
    if missing:
        facts.append("Course absent from enrolled list")
    return ". ".join(facts)


def course_decision(c):
    a, p, missing, switched, asked = course_facts(c)
    def ask(text):
        return Decision(text, "course_access")
    def review(reason):
        return Decision(reason=reason)
    if a in ("different", "unsure") and not switched and SWITCH not in asked:
        return ask(SWITCH)
    if a == "same" and p == "confirmed":
        return review("Enrollment verification needed. The student reports successful payment and the same account. Do not purchase the course again.")
    if not a and not p and not missing and not asked and not c.tried_steps:
        return ask(LIST)
    if not a and ACCOUNT not in asked:
        return ask(ACCOUNT)
    if a == "same" and not missing and LIST not in asked and not p:
        return ask(LIST)
    if not p and PAYMENT not in asked:
        return ask(PAYMENT)
    if p == "unconfirmed":
        return review("A specialist needs to verify payment and enrollment. Do not pay again or share card details.")
    if p == "free":
        return review("A specialist needs to verify access to the free course.")
    return review("The course is still missing. A specialist needs to verify enrollment. Do not purchase the course again.")


# Match completed actions, not suggestions, future actions, or negations.
ATTEMPTS = [
    (r"(?:signed|logged) out (?:and |then )?(?:(?:signed|logged) )?(?:back )?in", "Signed out and back in"),
    (r"(?:refreshed|reloaded) (?:the |my )?(?:page|course|browser|tab)", "Refreshed the page"),
    (r"(?:checked|tested|verified) (?:the |my )?(?:internet|network|wi-?fi|connection)", "Checked internet connection"),
    (r"(?:tried|switched to|used) (?:a |an )?(?:different|another|other|new) browser|switched browsers", "Switched browsers"),
    (r"(?:lowered|reduced|changed) (?:the |my )?(?:video |playback )?quality", "Lowered video quality"),
    (r"disabled (?:the |my )?(?:browser )?extensions", "Disabled browser extensions"),
    (r"(?:checked|reviewed|verified) (?:the |my )?(?:registered )?email(?: address)?", "Checked registered email"),
    (r"(?:checked|tried|used) (?:the |my )?(?:original|same) sign[ -]?in method", "Checked original sign-in method"),
    (r"(?:tried|used) (?:the )?account recovery", "Tried account recovery"),
    (r"(?:checked|reviewed) (?:my |the )?enrolled (?:courses|classes)", "Checked enrolled courses"),
    (r"(?:checked|reviewed|verified) (?:my |the )?(?:lesson |course )?progress", "Checked lesson progress"),
    (r"(?:checked|completed|finished) (?:all |the |my )*(?:required )?assessments", "Checked assessment status"),
    (r"(?:checked|verified) (?:the |my )?file (?:size and )?format", "Checked file format"),
    (r"(?:checked|verified) (?:the |my )?file (?:format and )?size", "Checked file size"),
]


def attempts(message):
    text = clean(message)
    found = []
    for pattern, name in ATTEMPTS:
        for match in re.finditer(r"\b(?:" + pattern + r")\b", text):
            if not re.search(r"\b(?:not|never|haven't|didn't|hasn't|hadn't)(?: yet| already)?\s*$", text[:match.start()]):
                found.append(name)
                break
    return found


def next_check(c, *, failed=False):
    topic = "progress" if c.issue_category == "learning_progress" else c.issue_category
    current = clean(c.messages[-1].content)
    user = " ".join(clean(m.content) for m in c.messages if m.role == "user")
    prior = [clean(m.content) for m in c.messages[:-1] if m.role == "assistant"]
    # Never carry an old checklist into a new, unrelated question.
    if prior and re.match(r"^(what|why|how|who|where|when|can you|do you)\b", current) and not STUCK.search(current):
        return None
    familiar = bool(failed or c.tried_steps or STUCK.search(current) or detect_frustration(current)["is_frustrated"])
    if topic == "course_access" and re.search(r"\b(?:missing|access|find|see|showing|bought|disappeared|not there|not visible|not listed|cannot open|can't open)\b", user):
        if not prior or familiar or question(last_guidance(c)) or re.search(r"same account|payment|enrolled (?:classes|courses)", current):
            return course_decision(c)
    if topic not in CHECKLISTS or not familiar:
        return None
    # A check needs evidence of the specific issue, not just a topic keyword.
    cues, steps, reason = CHECKLISTS[topic]
    if not re.search(cues, user):
        return None
    completed = " | ".join(clean(x) for x in c.tried_steps)
    for match, hint, action in steps:
        if re.search(match, completed) or any(re.search(hint, s) for s in prior):
            continue
        return Decision(action, topic)
    return Decision(reason=reason)


def guided_result(c, decision):
    message = clean(c.messages[-1].content)
    prefix = ""
    if detect_frustration(message)["is_frustrated"]:
        prefix = "I’m sorry this is still getting in your way. "
    elif c.tried_steps and len(c.messages) <= 3:
        prefix = "Thanks for trying those steps. "
    article = " ".join(ARTICLES[decision.topic].split())
    return {
        "answer": prefix + decision.text + " [Source 1]",
        "answer_origin": "guide", "grounded": True,
        "next_action": decision.text,
        "sources": [{"source_number": 1, "file": "demo_" + decision.topic + ".txt",
                     "page": None, "chunk_id": 0, "excerpt": article}],
    }
