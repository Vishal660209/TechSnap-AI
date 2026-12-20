from retrieval.embeddings import generate_embeddings

texts = [
    "Database connection timeout",
    "PostgreSQL connection failed",
    "Docker container startup error",
    "I love eating pizza"
]

embeddings = generate_embeddings(texts)

print("Total embeddings:", len(embeddings))
print("Embedding dimensions:", len(embeddings[0]))

for text, embedding in zip(texts, embeddings):

    print("\nText:", text)
    print("First 5 values:", embedding[:5])
    