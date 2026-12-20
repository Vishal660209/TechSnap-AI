from ingestion.loader import load_document

documents = load_document("data/troubleshooting.txt")

for document in documents:
    print("Source:", document["source"])
    print("File Type:", document["file_type"])
    print("Page:", document["page"])
    print("Content:", document["text"])