from pathlib import Path
from tempfile import TemporaryDirectory

from database import connection
from support.service import SupportService

import json


def mock_answer(**kwargs):

    return {
        "answer": "Follow the documented instructions.",
        "confidence": 0.85,
        "grounded": True,
        "sources": []
    }


with TemporaryDirectory() as temp_dir:

    connection.DB_PATH = Path(temp_dir) / "analytics.db"

    service = SupportService(
        answer_provider=mock_answer
    )

    # AI resolved conversation

    first = service.create(
        user_id="student_001",
        message="Where is my certificate?"
    )

    service.resolve(first["id"])

    # Escalated conversation

    second = service.create(
        user_id="student_002",
        message=(
            "My payment was deducted. "
            "Nothing works and I am getting frustrated."
        )
    )

    # Human resolved conversation

    third = service.create(
        user_id="student_003",
        message="My course is missing. I need a human agent."
    )

    service.add_agent_reply(
        third["id"],
        "I will check your enrollment."
    )

    service.resolve(
        third["id"],
        "Enrollment restored."
    )

    # Active conversation

    fourth = service.create(
        user_id="student_004",
        message="My lecture is buffering."
    )

    results = service.insights()

    print(json.dumps(results, indent=4))

    assert results["total_conversations"] == 4
    assert results["resolved_conversations"] == 2
    assert results["ai_resolved"] == 1
    assert results["human_resolved"] == 1
    assert results["active_tickets"] == 1
    assert results["escalation_rate"] == 50.0
    assert results["resolution_rate"] == 50.0
    assert results["ai_resolution_rate"] == 25.0

    print("\nALL ANALYTICS TESTS PASSED!")