import os
from pathlib import Path
import chromadb

from retrieval.embeddings import generate_embeddings


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "chroma_db"

client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

COLLECTION_NAME = (
    "techsnap_student_demo_v1"
    if os.getenv("TECHSNAP_STUDENT_DEMO") == "1"
    else "resolveai_knowledge"
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    embedding_function=None,
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(chunks: list[dict]) -> int:

    if not chunks:
        return 0

    texts = []
    ids = []
    metadatas = []

    for chunk in chunks:

        texts.append(chunk["text"])

        chunk_id = (
            f"{chunk['source']}_"
            f"page_{chunk['page']}_"
            f"chunk_{chunk['chunk_id']}"
        )

        ids.append(chunk_id)

        metadata = {
            "source": chunk["source"],
            "file_type": chunk["file_type"],
            "chunk_id": chunk["chunk_id"]
        }

        if chunk["page"] is not None:
            metadata["page"] = chunk["page"]

        metadatas.append(metadata)

    embeddings = generate_embeddings(texts)

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)


def get_document_count() -> int:
    return collection.count()


def get_indexed_documents() -> list[dict]:

    results = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in results["metadatas"] or []:

        source = metadata["source"]

        if source not in documents:
            documents[source] = {
                "filename": source,
                "file_type": metadata["file_type"],
                "chunk_count": 0
            }

        documents[source]["chunk_count"] += 1

    return list(documents.values())


def delete_document_vectors(filename: str) -> int:

    results = collection.get(
        where={"source": filename},
        include=[]
    )

    ids = results["ids"]

    if not ids:
        return 0

    collection.delete(ids=ids)

    return len(ids)

