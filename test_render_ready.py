import os
import sys
import time
import psutil


os.environ["LIGHTWEIGHT_MODE"] = "1"

start = time.perf_counter()


from api.server import app
from fastapi.testclient import TestClient
from retrieval.backend import search_documents


process = psutil.Process(os.getpid())


with TestClient(app) as client:

    response = client.get("/health")

    assert response.status_code == 200

    health = response.json()

    assert health["lightweight_mode"] is True
    assert health["total_chunks"] == 10

    result = search_documents(
        "My lecture keeps buffering"
    )

    startup_time = time.perf_counter() - start

    memory = (
        process.memory_info().rss
        / (1024 ** 2)
    )

    print("=" * 55)
    print("TECHSNAP RENDER READINESS TEST")
    print("=" * 55)

    print("API status:", health["status"])

    print(
        "Retrieval backend:",
        health["retrieval_backend"]
    )

    print("Articles:", health["total_chunks"])

    print(
        "Memory usage:",
        round(memory, 2),
        "MB"
    )

    print(
        "Startup time:",
        round(startup_time, 2),
        "seconds"
    )

    print(
        "Video similarity:",
        round(result[0]["similarity"], 4)
    )

    print("PyTorch loaded:", "torch" in sys.modules)

    print("ChromaDB loaded:", "chromadb" in sys.modules)

    assert "torch" not in sys.modules
    assert "chromadb" not in sys.modules

    if memory < 400:

        print("PASS: Within local memory target")

    else:

        print("WARNING: Further optimization required")

    print("=" * 55)