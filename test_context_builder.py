from support.context_builder import (
    build_contextual_query,
    is_follow_up
)


history = [
    {
        "role": "user",
        "content": "Why is my database connection timing out?"
    },
    {
        "role": "assistant",
        "content": "The PostgreSQL connection pool may be exhausted."
    }
]


questions = [
    "What is its default size?",
    "How can I fix it?",
    "What else can I try?",
    "Tell me more about this.",
    "Why is Redis consuming high memory?",
    "How do I restart Docker?"
]


for question in questions:

    query = build_contextual_query(
        question,
        history
    )

    print("=" * 60)
    print("Question:", question)
    print("Follow-up:", is_follow_up(question))
    print("Retrieval query:", query)
    print()