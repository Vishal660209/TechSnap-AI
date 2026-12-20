
from pathlib import Path

from ingestion.loader import load_document
from ingestion.chunker import chunk_documents
from retrieval.vector_store import store_chunks

def ingest_file(file_path: str) -> dict:

    path = Path(file_path)

    documents = load_document(str(path))

    chunks = chunk_documents(documents)

    if not chunks:
        raise ValueError(
            "No readable text found in the document"
        )

    stored_chunks = store_chunks(chunks)

    return {
        "filename": path.name,
        "documents_loaded": len(documents),
        "chunks_generated": len(chunks),
        "chunks_stored": stored_chunks
    }