from pathlib import Path
from tempfile import TemporaryDirectory

from database import connection
from support.service import SupportService


with TemporaryDirectory() as temp_dir:

    connection.DB_PATH = Path(temp_dir) / "test.db"

    print("Creating first service instance...")

    service = SupportService()

    result = service.create(
        user_id="student_001",
        message=(
            "I have already cleared the cache. "
            "Nothing works and I am getting frustrated."
        )
    )

    conversation_id = result["id"]

    print("Conversation ID:", conversation_id)
    print("Status:", result["status"])
    print("Tried steps:", result["tried_steps"])

    assert result["status"] == "escalated"

    ticket_id = result["escalation"]["ticket_id"]

    print("Ticket ID:", ticket_id)

    # Simulate restarting the service
    del service

    print("\nCreating a fresh service instance...")

    new_service = SupportService()

    restored = new_service.get(conversation_id)

    assert restored is not None

    assert restored["user_id"] == "student_001"

    assert restored["status"] == "escalated"

    assert len(restored["messages"]) == 2

    assert "Cleared the cache" in restored["tried_steps"]

    assert restored["escalation"]["ticket_id"] == ticket_id

    print("\nConversation restored successfully.")
    print("Messages restored:", len(restored["messages"]))
    print("Tried steps restored:", restored["tried_steps"])
    print("Ticket restored:", ticket_id)

    new_service.resolve(
        conversation_id,
        "Issue resolved by support"
    )

    final_service = SupportService()

    resolved = final_service.get(conversation_id)

    assert resolved["status"] == "resolved"

    assert len(resolved["messages"]) == 3

    print("Resolution saved successfully.")

    print("\nALL DATABASE PERSISTENCE TESTS PASSED!")
    