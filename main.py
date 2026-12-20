from rag.pipeline import ask_rag

print("RESOLVEAI - RAG MODE ACTIVE")
print("Type exit to quit.")

while True:
    question = input("\nYou: ").strip()

    if question.lower() == "exit":
        break

    if not question:
        continue

    try:
        result = ask_rag(question, min_similarity=0.20)

        print("\nResolveAI:")
        print(result["answer"])

        print("\nRetrieved Sources:")
        for source in result["sources"]:
            print(source)

    except Exception as e:
        print(f"Error: {e}")
