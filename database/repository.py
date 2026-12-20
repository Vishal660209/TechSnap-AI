from database.connection import execute
from contextlib import closing

from database.connection import (
    get_connection,
    initialize_database
)


class ConversationRepository:

    def __init__(self):

        initialize_database()

    def save(self, conversation):

        with closing(get_connection()) as conn, conn:

            execute(conn, """
                INSERT INTO conversations (
                    id,
                    user_id,
                    status,
                    issue_category,
                    summary,
                    last_confidence,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    issue_category = excluded.issue_category,
                    summary = excluded.summary,
                    last_confidence = excluded.last_confidence,
                    updated_at = excluded.updated_at
            """, (
                conversation.id,
                conversation.user_id,
                conversation.status,
                conversation.issue_category,
                conversation.summary,
                conversation.last_confidence,
                conversation.created_at,
                conversation.updated_at
            ))

            # Save only new messages
            existing_count = execute(conn, """
                SELECT COUNT(*) AS total
                FROM messages
                WHERE conversation_id = ?
            """, (conversation.id,)).fetchone()["total"]

            for message in conversation.messages[existing_count:]:

                execute(conn, """
                    INSERT INTO messages (
                        conversation_id,
                        role,
                        content,
                        timestamp
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    conversation.id,
                    message.role,
                    message.content,
                    message.timestamp
                ))

            # Save troubleshooting attempts
            for step in conversation.tried_steps:

                execute(conn, """
                    INSERT INTO tried_steps (
                        conversation_id,
                        step
                    )
                    VALUES (?, ?)
                    ON CONFLICT(conversation_id, step)
                    DO NOTHING
                """, (
                    conversation.id,
                    step
                ))

            # Save escalation ticket
            if conversation.escalation:

                ticket = conversation.escalation

                execute(conn, """
                    INSERT INTO tickets (
                        ticket_id,
                        conversation_id,
                        reason,
                        handoff_summary,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)

                    ON CONFLICT(conversation_id)
                    DO UPDATE SET
                        handoff_summary =
                            excluded.handoff_summary
                """, (
                    ticket.ticket_id,
                    conversation.id,
                    ticket.reason,
                    ticket.handoff_summary,
                    ticket.created_at
                ))

                if conversation.status == "resolved":

                    execute(conn, """
                        UPDATE tickets
                        SET status = 'resolved',
                            resolved_at = ?
                        WHERE conversation_id = ?
                    """, (
                        conversation.updated_at,
                        conversation.id
                    ))

    def get(self, conversation_id):

        from support.service import (
            Conversation,
            Message,
            Escalation
        )

        with closing(get_connection()) as conn:

            execute(conn, "BEGIN")

            row = execute(conn, """
                SELECT *
                FROM conversations
                WHERE id = ?
            """, (conversation_id,)).fetchone()

            if not row:
                return None

            conversation = Conversation(**dict(row))

            messages = execute(conn, """
                SELECT role, content, timestamp
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id
            """, (conversation_id,)).fetchall()

            conversation.messages = [
                Message(**dict(message))
                for message in messages
            ]

            steps = execute(conn, """
                SELECT step
                FROM tried_steps
                WHERE conversation_id = ?
                ORDER BY id
            """, (conversation_id,)).fetchall()

            conversation.tried_steps = [
                item["step"]
                for item in steps
            ]

            ticket = execute(conn, """
                SELECT
                    ticket_id,
                    reason,
                    created_at,
                    handoff_summary
                FROM tickets
                WHERE conversation_id = ?
            """, (conversation_id,)).fetchone()

            if ticket:

                conversation.escalation = Escalation(
                    **dict(ticket)
                )

            return conversation

    def values(self):

        with closing(get_connection()) as conn:

            rows = execute(conn, """
                SELECT id
                FROM conversations
                ORDER BY updated_at DESC
            """).fetchall()

        conversations = []

        for row in rows:

            conversation = self.get(row["id"])

            if conversation:
                conversations.append(conversation)

        return conversations