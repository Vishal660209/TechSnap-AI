
from pathlib import Path

from ingestion.loader import load_document
from ingestion.chunker import chunk_documents
from retrieval.vector_store import (
    store_chunks,
    get_document_count
)

DATA_DIR = Path(__file__).resolve().parent / "data"

SUPPORTED_TYPES = {".pdf", ".txt", ".log", ".md"}

def ingest_documents():

    total_chunks = 0

    for file in DATA_DIR.iterdir():

        if not file.is_file():
            continue

        if file.suffix.lower() not in SUPPORTED_TYPES:
            continue

        print(f"\nProcessing: {file.name}")

        documents = load_document(str(file))

        print(f"Documents loaded: {len(documents)}")

        chunks = chunk_documents(documents)

        print(f"Chunks generated: {len(chunks)}")

        stored = store_chunks(chunks)

        total_chunks += stored

        print(f"Chunks stored: {stored}")

    print("\nIngestion completed!")
    print(f"Chunks processed: {total_chunks}")
    print(f"Total database records: {get_document_count()}")

if __name__ == "__main__":
    ingest_documents()