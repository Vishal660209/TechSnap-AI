
from retrieval.search import search_documents

print("ResolveAI Semantic Search")
print("Type 'exit' to quit.\n")

while True:

    query = input("Search: ").strip()

    if query.lower() == "exit":
        break

    results = search_documents(query, top_k=3)

    if not results:
        print("No documents retrieved.")
        continue

    for index, result in enumerate(results, start=1):

        print("\n" + "=" * 50)

        print(f"Result: {index}")

        print(f"Similarity: {result['similarity']:.4f}")

        print(f"Distance: {result['distance']:.4f}")

        print(f"Source: {result['metadata']['source']}")

        print(f"Content:\n{result['text']}")

    print()