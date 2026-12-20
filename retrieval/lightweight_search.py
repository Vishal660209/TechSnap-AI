import numpy as np
import onnxruntime as ort

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from student_knowledge import ARTICLES


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


model_path = hf_hub_download(
    repo_id=MODEL_NAME,
    filename="onnx/model_quint8_avx2.onnx"
)

tokenizer_path = hf_hub_download(
    repo_id=MODEL_NAME,
    filename="tokenizer.json"
)


tokenizer = Tokenizer.from_file(tokenizer_path)

tokenizer.enable_truncation(max_length=256)


options = ort.SessionOptions()

options.intra_op_num_threads = 1
options.inter_op_num_threads = 1
options.enable_cpu_mem_arena = False


session = ort.InferenceSession(
    model_path,
    sess_options=options,
    providers=["CPUExecutionProvider"]
)


def generate_embedding(text: str):

    encoded = tokenizer.encode(text)

    inputs = {
        "input_ids": np.array(
            [encoded.ids],
            dtype=np.int64
        ),
        "attention_mask": np.array(
            [encoded.attention_mask],
            dtype=np.int64
        ),
        "token_type_ids": np.array(
            [encoded.type_ids],
            dtype=np.int64
        )
    }

    required_inputs = {
        item.name for item in session.get_inputs()
    }

    inputs = {
        key: value
        for key, value in inputs.items()
        if key in required_inputs
    }

    outputs = session.run(None, inputs)

    token_embeddings = outputs[0]

    mask = inputs["attention_mask"][
        :, :, None
    ].astype(np.float32)

    embedding = (
        (token_embeddings * mask).sum(axis=1)
        / np.maximum(mask.sum(axis=1), 1e-9)
    )[0]

    norm = np.linalg.norm(embedding)

    return embedding / max(norm, 1e-12)


documents = []

for topic, content in ARTICLES.items():

    documents.append({
        "id": topic,
        "text": " ".join(content.split()),
        "metadata": {
            "source": f"demo_{topic}.txt",
            "chunk_id": 0,
            "file_type": ".txt"
        }
    })


document_embeddings = np.stack([
    generate_embedding(document["text"])
    for document in documents
])


def search_documents(
    query: str,
    top_k: int = 3
) -> list[dict]:

    if not query.strip() or top_k <= 0:
        return []

    query_embedding = generate_embedding(query)

    similarities = (
        document_embeddings @ query_embedding
    )

    indices = np.argsort(
        -similarities
    )[:top_k]

    results = []

    for index in indices:

        similarity = float(similarities[index])

        results.append({
            **documents[index],
            "similarity": similarity,
            "distance": 1 - similarity
        })

    return results


def get_document_count():

    return len(documents)