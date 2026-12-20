
from pathlib import Path
import pymupdf


def load_document(file_path: str) -> list[dict]:

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    extension = path.suffix.lower()
    documents = []

    if extension == ".pdf":

        with pymupdf.open(path) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                documents.append({
                    "text": page.get_text(),
                    "source": path.name,
                    "page": page_number,
                    "file_type": extension
                })

    elif extension in [".txt", ".log", ".md"]:

        text = path.read_text(encoding="utf-8")

        documents.append({
            "text": text,
            "source": path.name,
            "page": None,
            "file_type": extension
        })

    else:
        raise ValueError(f"Unsupported file type: {extension}")

    return documents
