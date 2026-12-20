from support.confidence import evaluate_confidence


test_cases = [
    ("Database pool size", 0.3983, "medium"),
    ("Redis port", 0.5062, "high"),
    ("API authentication", 0.5305, "high"),
    ("Weak match", 0.2211, "low"),
    ("Unrelated question", 0.1242, "low"),
    ("Boundary test", 0.35, "medium"),
    ("Below boundary", 0.3499, "low"),
]


for question, similarity, expected in test_cases:

    sources = [
        {
            "similarity": similarity
        }
    ]

    result = evaluate_confidence(sources)

    print("=" * 50)
    print("Question:", question)
    print("Confidence:", result["confidence"])
    print("Level:", result["confidence_level"])
    print("Reliable retrieval:", result["reliable_retrieval"])

    assert result["confidence_level"] == expected


empty_result = evaluate_confidence([])

assert empty_result["confidence"] == 0.0
assert empty_result["reliable_retrieval"] is False

print("\nAll confidence tests passed!")