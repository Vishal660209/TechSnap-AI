
from retrieval.embeddings import generate_embeddings
from retrieval.vector_store import collection


def search_documents(
    query: str,
    top_k: int = 3
) -> list[dict]:

    if not query.strip():
        return []

    total_documents = collection.count()

    if total_documents == 0 or top_k <= 0:
        return []

    query_embedding = generate_embeddings([query])[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_documents),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_documents = []

    for index in range(len(results["ids"][0])):

        distance = results["distances"][0][index]

        similarity = 1 - distance

        retrieved_documents.append({
            "id": results["ids"][0][index],
            "text": results["documents"][0][index],
            "metadata": results["metadatas"][0][index],
            "distance": distance,
            "similarity": similarity
        })

    return retrieved_documents
