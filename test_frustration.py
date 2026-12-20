from support.frustration import detect_frustration

test_messages = [
    "How do I configure PostgreSQL?",

    "Please help me.",

    "I already tried restarting the server.",

    "Nothing works. I am getting frustrated.",

    "I already checked the idle connections and "
    "reviewed the connection pool configuration. "
    "It is still not working and I am getting frustrated."
]

for message in test_messages:

    result = detect_frustration(message)

    print("=" * 60)
    print("Message:", message)
    print("Severity:", result["severity"])
    print("Score:", result["score"])
    print("Matched:", result["matched_patterns"])
    print("Escalation:", result["recommend_escalation"])
    