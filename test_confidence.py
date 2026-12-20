from rag.pipeline import ask_rag


test_cases = [
    {
        "question": "What is its default size?",
        "retrieval_query": (
            "Why is my database connection timing out? "
            "What is its default size?"
        ),
        "context": (
            "User: Why is my database connection timing out?\n"
            "Assistant: The PostgreSQL connection pool "
            "may be exhausted."
        )
    },
    {
        "question": "What is the default Redis port?",
        "retrieval_query": "What is the default Redis port?",
        "context": ""
    },
    {
        "question": "How do I fix API authentication failure?",
        "retrieval_query": (
            "How do I fix API authentication failure?"
        ),
        "context": ""
    },
    {
        "question": "What is the capital of France?",
        "retrieval_query": "What is the capital of France?",
        "context": ""
    },
    {
        "question": "How do I cancel my subscription?",
        "retrieval_query": "How do I cancel my subscription?",
        "context": ""
    }
]


for case in test_cases:

    result = ask_rag(
        question=case["question"],
        retrieval_query=case["retrieval_query"],
        conversation_context=case["context"],
        top_k=3,
        min_similarity=0.20
    )

    print("=" * 60)

    print("Question:", case["question"])
    print("Answer:", result["answer"])
    print("Confidence:", result["confidence"])
    print("Grounded:", result["grounded"])

    if result["sources"]:

        print(
            "Best similarity:",
            round(result["sources"][0]["similarity"], 4)
        )

    else:
        print("Best similarity: No relevant source")

    print()