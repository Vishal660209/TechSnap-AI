
from pathlib import Path

from fastapi import APIRouter

from retrieval.vector_store import (
    get_indexed_documents,
    get_document_count
)

from retrieval.embeddings import MODEL_NAME

router = APIRouter(tags=["Statistics"])

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
DB_DIR = BASE_DIR / "chroma_db"

def get_folder_size(folder: Path) -> int:

    if not folder.exists():
        return 0

    return sum(
        file.stat().st_size
        for file in folder.rglob("*")
        if file.is_file()
    )

@router.get("/stats")
def get_statistics():

    documents = get_indexed_documents()

    file_types = {}

    for document in documents:

        file_type = document["file_type"]

        file_types[file_type] = (
            file_types.get(file_type, 0) + 1
        )

    total_documents = len(documents)
    total_chunks = get_document_count()

    average_chunks = (
        round(total_chunks / total_documents, 2)
        if total_documents > 0
        else 0
    )

    return {
        "total_documents": total_documents,
        "total_chunks": total_chunks,
        "average_chunks_per_document": average_chunks,
        "file_type_distribution": file_types,
        "document_storage_bytes": get_folder_size(
            DATA_DIR
        ),
        "vector_storage_bytes": get_folder_size(
            DB_DIR
        ),
        "embedding_model": MODEL_NAME,
        "embedding_dimensions": 384,
        "vector_database": "ChromaDB",
        "similarity_metric": "cosine"
    }