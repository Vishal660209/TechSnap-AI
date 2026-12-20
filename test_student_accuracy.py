from retrieval.search import search_documents
from retrieval.vector_store import collection
from support.confidence import MEDIUM_THRESHOLD


TEST_CASES = [
    (
        "I purchased a course but cannot find it",
        "demo_course_access.txt"
    ),
    (
        "Where is my completion certificate?",
        "demo_certificate.txt"
    ),
    (
        "I cannot sign into my account",
        "demo_login.txt"
    ),
    (
        "Money was deducted but enrollment failed",
        "demo_payment.txt"
    ),
    (
        "My lecture keeps buffering",
        "demo_video_playback.txt"
    ),
    (
        "I cannot upload my assignment",
        "demo_assignment.txt"
    ),
    (
        "My completed lessons show incomplete",
        "demo_progress.txt"
    ),
    (
        "Where can I check my internship application?",
        "demo_internship.txt"
    ),
    (
        "I want a refund",
        "demo_refund.txt"
    ),
    (
        "My quiz submission failed",
        "demo_quiz.txt"
    )
]


if collection.name != "techsnap_student_demo_v1":

    raise RuntimeError(
        "Student demo mode is not enabled."
    )


top_1_correct = 0
top_3_correct = 0


for question, expected_source in TEST_CASES:

    results = search_documents(
        question,
        top_k=3
    )

    accepted = [
        result for result in results
        if result["similarity"] >= MEDIUM_THRESHOLD
    ]

    sources = [
        result["metadata"]["source"]
        for result in accepted
    ]

    print("=" * 55)
    print("Question:", question)
    print("Expected:", expected_source)

    if results:

        print(
            "Best match:",
            results[0]["metadata"]["source"]
        )

        print(
            "Similarity:",
            round(results[0]["similarity"], 4)
        )

    if sources and sources[0] == expected_source:

        top_1_correct += 1
        print("Top 1: PASS")

    else:
        print("Top 1: FAIL")

    if expected_source in sources:

        top_3_correct += 1
        print("Top 3: PASS")

    else:
        print("Top 3: FAIL")


total = len(TEST_CASES)

print("\n" + "=" * 55)
print("TECHSNAP RETRIEVAL ACCURACY REPORT")
print("=" * 55)

print("Total questions:", total)

print(
    "Top-1 accuracy:",
    round(top_1_correct / total * 100, 2),
    "%"
)

print(
    "Top-3 hit rate:",
    round(top_3_correct / total * 100, 2),
    "%"
)