import os
import secrets

from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI
from fastapi.testclient import TestClient

from database import connection


def run_test():

    with TemporaryDirectory() as temp_dir:

        connection.DB_PATH = (
            Path(temp_dir) / "agent_test.db"
        )

        test_key = secrets.token_urlsafe(32)

        os.environ["AGENT_API_KEY"] = test_key

        from api.support import router as support_router
        from api.agents import router as agent_router

        app = FastAPI()

        app.include_router(support_router)
        app.include_router(agent_router)

        headers = {
            "X-Agent-Key": test_key
        }

        with TestClient(app) as client:

            print("\nTECHSNAP AGENT WORKFLOW TEST")
            print("=" * 50)

            # Test 1 - Create frustrated conversation

            response = client.post(
                "/support/conversations",
                json={
                    "user_id": "student_001",
                    "message": (
                        "I already cleared the cache. "
                        "Nothing works and I am "
                        "getting frustrated."
                    ),
                    "tried_steps": []
                }
            )

            assert response.status_code == 201, response.text

            data = response.json()

            assert data["status"] == "escalated"

            conversation_id = data["id"]
            ticket_id = data["escalation"]["ticket_id"]

            print("PASS: Ticket created")
            print("Ticket ID:", ticket_id)

            # Test 2 - Unauthorized access

            response = client.get("/agents/tickets")

            assert response.status_code == 401

            print("PASS: Unauthorized access blocked")

            # Test 3 - List tickets

            response = client.get(
                "/agents/tickets",
                headers=headers
            )

            assert response.status_code == 200
            assert response.json()["total_tickets"] == 1

            print("PASS: Ticket listing")

            # Test 4 - View ticket details

            response = client.get(
                f"/agents/tickets/{ticket_id}",
                headers=headers
            )

            assert response.status_code == 200

            details = response.json()

            assert (
                "Cleared the cache"
                in details["conversation"]["tried_steps"]
            )

            print("PASS: Conversation context preserved")

            # Test 5 - Assign agent

            response = client.post(
                f"/agents/tickets/{ticket_id}/assign",
                headers=headers
            )

            assert response.status_code == 200, response.text

            assert (
                response.json()["ticket"]["status"]
                == "in_progress"
            )

            print("PASS: Agent assigned")

            # Test 6 - Send human reply

            response = client.post(
                f"/agents/tickets/{ticket_id}/reply",
                headers=headers,
                json={
                    "message": (
                        "Hello! I can see the steps "
                        "you have already tried. "
                        "Let me investigate this."
                    )
                }
            )

            assert response.status_code == 200, response.text

            messages = response.json()[
                "conversation"
            ]["messages"]

            assert messages[-1]["role"] == "agent"

            print("PASS: Human agent reply")

            # Test 7 - Customer responds after takeover

            response = client.post(
                f"/support/conversations/{conversation_id}/messages",
                json={
                    "message": "Thank you, please check.",
                    "tried_steps": []
                }
            )

            assert response.status_code == 200

            data = response.json()

            assert data["messages"][-1]["role"] == "user"

            assert data["escalation"]["ticket_id"] == ticket_id

            print("PASS: AI takeover prevention")
            print("PASS: Original ticket preserved")

            # Test 8 - Resolve ticket

            response = client.post(
                f"/agents/tickets/{ticket_id}/resolve",
                headers=headers,
                json={
                    "resolution_note": (
                        "Student access restored."
                    )
                }
            )

            assert response.status_code == 200, response.text

            assert (
                response.json()["ticket"]["status"]
                == "resolved"
            )

            print("PASS: Ticket resolved")

            # Test 9 - Prevent replies after resolution

            response = client.post(
                f"/agents/tickets/{ticket_id}/reply",
                headers=headers,
                json={
                    "message": "Another reply"
                }
            )

            assert response.status_code == 409

            print("PASS: Resolved ticket protected")

            print("=" * 50)
            print("ALL AGENT WORKFLOW TESTS PASSED!")


if __name__ == "__main__":
    run_test()