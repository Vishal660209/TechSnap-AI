import os
import secrets

from contextlib import closing
from database.connection import execute
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Security
)

from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from database.connection import get_connection
from api.support import service


load_dotenv()


agent_key_header = APIKeyHeader(
    name="X-Agent-Key",
    auto_error=False
)


def verify_agent(
    key: str | None = Security(agent_key_header)
):

    expected = os.getenv("AGENT_API_KEY")

    if not expected:

        raise HTTPException(
            status_code=503,
            detail="Agent access is not configured"
        )

    if not key or not secrets.compare_digest(
        key.encode(),
        expected.encode()
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid agent credentials"
        )

    return "agent_001"


router = APIRouter(
    prefix="/agents",
    tags=["Human Support Agents"],
    dependencies=[Depends(verify_agent)]
)


class AgentReply(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=3000
    )


class AgentResolution(BaseModel):

    resolution_note: str = Field(
        min_length=1,
        max_length=2000
    )


def find_ticket(ticket_id: str):

    with closing(get_connection()) as conn:

        ticket = execute(conn, """
            SELECT *
            FROM tickets
            WHERE ticket_id = ?
        """, (ticket_id,)).fetchone()

        if not ticket:

            raise HTTPException(
                status_code=404,
                detail="Ticket not found"
            )

        return dict(ticket)


@router.get("/tickets")
def list_tickets(status: str | None = None):

    with closing(get_connection()) as conn:

        query = """
            SELECT
                t.ticket_id,
                t.conversation_id,
                t.reason,
                t.status,
                t.assigned_agent,
                t.created_at,
                t.resolved_at,
                t.handoff_summary,
                c.user_id,
                c.issue_category
            FROM tickets t
            JOIN conversations c
            ON t.conversation_id = c.id
        """

        params = []

        if status:

            query += " WHERE t.status = ?"
            params.append(status)

        query += " ORDER BY t.created_at DESC"

        rows = execute(conn, 
            query,
            params
        ).fetchall()

        return {
            "total_tickets": len(rows),
            "tickets": [
                dict(row) for row in rows
            ]
        }


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str):

    ticket = find_ticket(ticket_id)

    conversation = service.get(
        ticket["conversation_id"]
    )

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "ticket": ticket,
        "conversation": conversation
    }


@router.post("/tickets/{ticket_id}/assign")
def assign_ticket(
    ticket_id: str,
    agent: str = Depends(verify_agent)
):

    find_ticket(ticket_id)

    with closing(get_connection()) as conn, conn:

        result = execute(conn, """
            UPDATE tickets
            SET assigned_agent = ?,
                status = 'in_progress'
            WHERE ticket_id = ?
              AND status = 'open'
              AND assigned_agent IS NULL
        """, (
            agent,
            ticket_id
        ))

        if result.rowcount == 0:

            raise HTTPException(
                status_code=409,
                detail="Ticket already assigned or resolved"
            )

    return {
        "message": "Ticket assigned successfully",
        "ticket": find_ticket(ticket_id)
    }


def check_assignment(ticket_id: str, agent: str):

    ticket = find_ticket(ticket_id)

    if ticket["status"] == "resolved":

        raise HTTPException(
            status_code=409,
            detail="Ticket is already resolved"
        )

    if ticket["assigned_agent"] != agent:

        raise HTTPException(
            status_code=403,
            detail="Assign this ticket to yourself first"
        )

    return ticket


@router.post("/tickets/{ticket_id}/reply")
def reply_to_ticket(
    ticket_id: str,
    request: AgentReply,
    agent: str = Depends(verify_agent)
):

    ticket = check_assignment(ticket_id, agent)

    message = request.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:

        conversation = service.add_agent_reply(
            ticket["conversation_id"],
            message
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Agent reply sent successfully",
        "ticket_id": ticket_id,
        "agent": agent,
        "conversation": conversation
    }


@router.post("/tickets/{ticket_id}/resolve")
def resolve_ticket(
    ticket_id: str,
    request: AgentResolution,
    agent: str = Depends(verify_agent)
):

    ticket = check_assignment(ticket_id, agent)

    note = request.resolution_note.strip()

    if not note:

        raise HTTPException(
            status_code=400,
            detail="Resolution note cannot be empty"
        )

    conversation = service.resolve(
        ticket["conversation_id"],
        note
    )

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Ticket resolved successfully",
        "ticket": find_ticket(ticket_id),
        "conversation": conversation
    }