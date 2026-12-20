
import logging
from pathlib import Path

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException
)
from retrieval.vector_store import (
    get_indexed_documents,
    delete_document_vectors
)
from ingestion.service import ingest_file
from retrieval.vector_store import collection

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".log",
    ".md"
}

MAX_FILE_SIZE = 10 * 1024 * 1024

@router.post("/upload", status_code=201)
def upload_document(file: UploadFile = File(...)):

    filename = file.filename or ""

    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or ":" in filename
        or filename in {".", ".."}
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type"
        )

    content = file.file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="File is empty"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds 10 MB limit"
        )

    file_path = DATA_DIR / filename

    if file_path.exists():
        raise HTTPException(
            status_code=409,
            detail="Document already exists"
        )

    try:
        with file_path.open("xb") as output_file:
            output_file.write(content)

    except FileExistsError:
        raise HTTPException(
            status_code=409,
            detail="Document already exists"
        )

    try:
        result = ingest_file(str(file_path))

        return {
            "message": "Document uploaded and indexed",
            **result
        }

    except Exception as exc:

        logger.exception("Document ingestion failed")

        try:
            collection.delete(
                where={"source": filename}
            )
        except Exception:
            logger.exception("Vector cleanup failed")

        file_path.unlink(missing_ok=True)

        if isinstance(exc, ValueError):
            raise HTTPException(
                status_code=422,
                detail="Document contains no readable text or invalid data"
            )

        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed"
        )

@router.get("")
def list_documents():

    documents = get_indexed_documents()

    for document in documents:

        file_path = DATA_DIR / document["filename"]

        document["file_exists"] = file_path.is_file()

        document["size_bytes"] = (
            file_path.stat().st_size
            if file_path.is_file()
            else 0
        )

        document["status"] = "indexed"

    return {
        "total_documents": len(documents),
        "documents": documents
    }

@router.delete("/{filename}")
def delete_document(filename: str):

    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or ":" in filename
        or filename in {".", ".."}
        or Path(filename).suffix.lower()
        not in ALLOWED_EXTENSIONS
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    file_path = DATA_DIR / filename

    indexed = collection.get(
        where={"source": filename},
        include=[]
    )

    if not indexed["ids"] and not file_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:

        deleted_chunks = delete_document_vectors(
            filename
        )

        file_path.unlink(missing_ok=True)

        return {
            "message": "Document deleted successfully",
            "filename": filename,
            "deleted_chunks": deleted_chunks
        }

    except Exception:

        logger.exception("Document deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete document"
        )