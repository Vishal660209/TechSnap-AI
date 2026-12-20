import re


FRUSTRATION_PATTERNS = {
    "high": [
        r"\bfed up\b",
        r"\bnothing works\b",
        r"\bwaste of time\b",
        r"\bextremely frustrated\b",
        r"\btried everything\b",
        r"\bthis is ridiculous\b",
        r"\buseless\b",
        r"\breally angry\b",
        r"\bgetting frustrated\b"
    ],

    "medium": [
        r"\bfrustrated\b",
        r"\bstill not working\b",
        r"\bstill failing\b",
        r"\bsame problem\b",
        r"\balready tried\b",
        r"\bdoesn't work\b",
        r"\bno improvement\b",
        r"\bnot resolved\b"
    ],

    "low": [
        r"\bplease help\b",
        r"\bconfused\b",
        r"\bhaving trouble\b",
        r"\bneed help\b"
    ]
}


def detect_frustration(message: str) -> dict:

    text = message.casefold()

    matched_patterns = []
    score = 0

    weights = {
        "high": 3,
        "medium": 2,
        "low": 1
    }

    matched_spans = []

    for level, patterns in FRUSTRATION_PATTERNS.items():

        for pattern in patterns:

            match = re.search(pattern, text)

            if not match:
                continue

            start, end = match.span()

            if any(
                start < previous_end and end > previous_start
                for previous_start, previous_end in matched_spans
            ):
                continue

            matched_spans.append((start, end))
            matched_patterns.append(match.group())

            score += weights[level]

    if score >= 5:
        severity = "high"

    elif score >= 2:
        severity = "medium"

    elif score >= 1:
        severity = "low"

    else:
        severity = "neutral"

    return {
        "severity": severity,
        "score": score,
        "matched_patterns": matched_patterns,
        "is_frustrated": score >= 2,
        "recommend_escalation": score >= 5
    }