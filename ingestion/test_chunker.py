from ingestion.loader import load_document
from ingestion.chunker import chunk_documents

documents = load_document("data/troubleshooting.txt")

chunks = chunk_documents(documents)

print("Total documents:", len(documents))
print("Total chunks:", len(chunks))

for chunk in chunks:
    print("-" * 50)
    print("Chunk ID:", chunk["chunk_id"])
    print("Source:", chunk["source"])
    print("Length:", len(chunk["text"]))
    print("Content:", chunk["text"])