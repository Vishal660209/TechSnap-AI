HIGH_THRESHOLD = 0.50
MEDIUM_THRESHOLD = 0.35


def evaluate_confidence(
    sources: list[dict]
) -> dict:

    if not sources:
        return {
            "confidence": 0.0,
            "confidence_level": "low",
            "reliable_retrieval": False
        }

    best_similarity = max(
        source["similarity"]
        for source in sources
    )

    confidence = max(
        0.0,
        min(1.0, best_similarity)
    )

    if confidence >= HIGH_THRESHOLD:

        level = "high"

    elif confidence >= MEDIUM_THRESHOLD:

        level = "medium"

    else:

        level = "low"

    return {
        "confidence": round(confidence, 4),
        "confidence_level": level,
        "reliable_retrieval": level != "low"
    }