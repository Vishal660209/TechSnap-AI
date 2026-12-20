from retrieval.vector_store import (
    get_indexed_documents,
    get_document_count
)

from retrieval.search import search_documents


print("=" * 60)
print("INDEXED DOCUMENTS")
print("=" * 60)

documents = get_indexed_documents()

for document in documents:

    print("Filename:", document["filename"])
    print("Chunks:", document["chunk_count"])
    print()

print("Total chunks:", get_document_count())


queries = [
    "What is the default Redis port?",
    "Redis",
    "Redis cache connection failure",
    "Default connection pool size",
    "How do I cancel my subscription?",
    "What is the capital of France?"
]


for query in queries:

    print("\n" + "=" * 60)
    print("QUERY:", query)
    print("=" * 60)

    results = search_documents(
        query=query,
        top_k=5
    )

    if not results:
        print("No documents retrieved.")
        continue

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")

        print(
            "Source:",
            result["metadata"]["source"]
        )

        print(
            "Chunk ID:",
            result["metadata"]["chunk_id"]
        )

        print(
            "Similarity:",
            round(result["similarity"], 4)
        )

        print(
            "Contains Redis port:",
            "6379" in result["text"]
        )