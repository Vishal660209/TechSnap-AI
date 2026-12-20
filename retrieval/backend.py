import os

from dotenv import load_dotenv


load_dotenv()


LIGHTWEIGHT = (
    os.getenv("LIGHTWEIGHT_MODE", "0") == "1"
)


if LIGHTWEIGHT:

    from retrieval.lightweight_search import (
        search_documents,
        get_document_count
    )

    BACKEND_NAME = "ONNX + NumPy"

else:

    from retrieval.search import search_documents

    from retrieval.vector_store import get_document_count

    BACKEND_NAME = "ChromaDB + Sentence Transformers"


print(f"TechSnap retrieval backend: {BACKEND_NAME}")
