import re


# Match only a whole, simple sign-in complaint. Keep details, explicit
# handoffs, sensitive requests and longer multi-issue questions intact.
_SIGN_IN_PROBLEM = re.compile(
    r"(?:(?:hi+|hey|hello)(?:\s+there)?[,\s!.]+)?"
    r"(?:i\s*)?(?:can\s*(?:not|['’]?\s*t)|cna\s*['’]?\s*t|"
    r"(?:am\s+)?(?:unable|not able)\s+to|having trouble)\s*"
    r"(?:log(?:ging)?|sign(?:ing)?)\s*in"
    r"(?:\s*(?:to|into)\s+(?:my\s+)?(?:techsnap\s+)?(?:student\s+)?account)?"
    r"[.!?]*", re.I
)
SIGN_IN_QUERY = "I cannot log in to my student account."


def normalize_support_query(message: str) -> str:
    if _SIGN_IN_PROBLEM.fullmatch(" ".join(message.split())):
        return SIGN_IN_QUERY
    return message


FOLLOW_UP_PATTERNS = [
    r"\bit\b",
    r"\bits\b",
    r"\bthis\b",
    r"\bthat\b",
    r"\bthese\b",
    r"\bthose\b",
    r"\bthey\b",
    r"\bthem\b",
    r"\bwhat else\b",
    r"\bwhy so\b",
    r"\bwhat next\b",
    r"\bstill\b",
    r"\bsame issue\b",
    r"\bsame problem\b",
    r"\bhow about\b",
    r"\btell me more\b",
    r"\bdefault size\b",
    r"\bdefault value\b",
    r"\bhow much\b"
]


def is_follow_up(message: str) -> bool:

    text = message.casefold().strip()

    return any(
        re.search(pattern, text)
        for pattern in FOLLOW_UP_PATTERNS
    )


def build_contextual_query(
    current_message: str,
    previous_messages: list[dict]
) -> str:

    current_message = current_message.strip()

    if not previous_messages:
        return current_message

    if not is_follow_up(current_message):
        return current_message

    previous_users = [
        message["content"]
        for message in previous_messages
        if message["role"] == "user"
        and message["content"].strip()
    ]

    if not previous_users:
        return current_message

    previous_issue = previous_users[-1]

    for message in reversed(previous_users):

        if not is_follow_up(message):
            previous_issue = message
            break

    contextual_query = (
        f"{previous_issue} "
        f"{current_message}"
    )

    return contextual_query
