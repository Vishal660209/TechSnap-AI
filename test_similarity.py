
import numpy as np
from retrieval.embeddings import generate_embeddings

texts = [
    "Database connection timeout",
    "PostgreSQL connection failed",
    "Docker container startup error",
    "I love eating pizza"
]

embeddings = generate_embeddings(texts)

query_embedding = embeddings[0]

for text, embedding in zip(texts, embeddings):

    similarity = np.dot(query_embedding, embedding)

    print(f"{similarity:.4f} | {text}")
