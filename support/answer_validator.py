import re


CITATION_PATTERN = re.compile(
    r"\[Source\s+(\d+)\]",
    re.IGNORECASE
)

NUMBER_PATTERN = re.compile(
    r"\b\d+(?:\.\d+)?\b"
)


def validate_answer(
    answer: str,
    documents: list[dict]
) -> dict:

    if not answer or not answer.strip():

        return {
            "valid": False,
            "reason": "Empty answer"
        }

    if not documents:

        return {
            "valid": False,
            "reason": "No supporting documents"
        }

    if "INSUFFICIENT_EVIDENCE" in answer.upper():

        return {
            "valid": False,
            "reason": "Insufficient evidence"
        }

    citations = CITATION_PATTERN.findall(answer)

    if not citations:

        return {
            "valid": False,
            "reason": "Missing source citations"
        }

    cited_documents = []

    for citation in citations:

        index = int(citation) - 1

        if index < 0 or index >= len(documents):

            return {
                "valid": False,
                "reason": "Invalid source citation"
            }

        cited_documents.append(
            documents[index]["text"]
        )

    evidence = "\n".join(cited_documents)

    clean_answer = CITATION_PATTERN.sub(
        "",
        answer
    )

    answer_numbers = set(
        NUMBER_PATTERN.findall(clean_answer)
    )

    evidence_numbers = set(
        NUMBER_PATTERN.findall(evidence)
    )

    unsupported_numbers = (
        answer_numbers - evidence_numbers
    )

    if unsupported_numbers:

        return {
            "valid": False,
            "reason": "Unsupported numerical information"
        }

    return {
        "valid": True,
        "reason": "Basic evidence checks passed"
    }