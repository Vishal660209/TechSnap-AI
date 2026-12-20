from support.answer_validator import validate_answer


documents = [
    {
        "text": (
            "Default Redis port: 6379. "
            "Review Redis memory usage."
        )
    }
]


tests = [
    (
        "The default Redis port is 6379 [Source 1].",
        True
    ),
    (
        "The default Redis port is 9999 [Source 1].",
        False
    ),
    (
        "The default Redis port is 6379 [Source 5].",
        False
    ),
    (
        "The default Redis port is 6379.",
        False
    ),
    (
        "INSUFFICIENT_EVIDENCE",
        False
    ),
    (
        "",
        False
    )
]


for answer, expected in tests:

    result = validate_answer(
        answer,
        documents
    )

    print("=" * 60)
    print("Answer:", answer)
    print("Valid:", result["valid"])
    print("Reason:", result["reason"])

    assert result["valid"] == expected


print("\nAll answer validation tests passed!")
