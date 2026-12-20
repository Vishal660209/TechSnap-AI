import os
import sys
import time
import psutil


start = time.perf_counter()

from retrieval.lightweight_search import (
    search_documents
)


process = psutil.Process(os.getpid())

startup_time = time.perf_counter() - start


questions = [
    ("I purchased a course but cannot find it", "course_access"),
    ("Where is my completion certificate?", "certificate"),
    ("I cannot sign into my account", "login"),
    ("Money was deducted but enrollment failed", "payment"),
    ("My lecture keeps buffering", "video_playback"),
    ("I cannot upload my assignment", "assignment"),
    ("My completed lessons show incomplete", "progress"),
    ("Where can I check my internship application?", "internship"),
    ("I want a refund", "refund"),
    ("My quiz submission failed", "quiz")
]


correct = 0
latencies = []


for question, expected in questions:

    start = time.perf_counter()

    results = search_documents(question)

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    latencies.append(elapsed)

    best = results[0]

    passed = (
        best["id"] == expected
        and best["similarity"] >= 0.35
    )

    if passed:
        correct += 1

    print("=" * 50)
    print("Question:", question)
    print("Expected:", expected)
    print("Retrieved:", best["id"])
    print("Similarity:", round(best["similarity"], 4))
    print("Latency:", round(elapsed, 2), "ms")
    print("Result:", "PASS" if passed else "FAIL")


memory_mb = process.memory_info().rss / (1024 ** 2)

print("\n" + "=" * 50)
print("TECHSNAP LIGHTWEIGHT BENCHMARK")
print("=" * 50)

print("Accuracy:", correct / len(questions) * 100, "%")

print("Memory:", round(memory_mb, 2), "MB")

print("Startup:", round(startup_time, 2), "seconds")

print(
    "Average retrieval latency:",
    round(sum(latencies) / len(latencies), 2),
    "ms"
)

print("PyTorch loaded:", "torch" in sys.modules)

print("ChromaDB loaded:", "chromadb" in sys.modules)
