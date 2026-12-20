import os
from uuid import uuid4
from unittest.mock import patch

from psycopg import sql
from database import connection


os.environ["DB_BACKEND"] = "postgres"

schema_name = "test_" + uuid4().hex

original_connection = connection.get_connection


def isolated_connection():

    conn = original_connection()

    conn.execute(
        sql.SQL("SET LOCAL search_path TO {}").format(
            sql.Identifier(schema_name)
        )
    )

    return conn


def run_cloud_test():

    print("=" * 50)
    print("TECHSNAP NEON DATABASE TEST")
    print("=" * 50)

    with original_connection() as conn:

        conn.execute(
            sql.SQL("CREATE SCHEMA {}").format(
                sql.Identifier(schema_name)
            )
        )

    print("PASS: Isolated cloud test schema created")

    try:

        with patch.object(
            connection,
            "get_connection",
            isolated_connection
        ):

            from test_agent_workflow import run_test

            run_test()

            with isolated_connection() as conn:

                result = conn.execute("""
                    SELECT COUNT(*) AS total
                    FROM conversations
                """).fetchone()

                assert result["total"] == 1

                print("PASS: Cloud persistence verified")

    finally:

        with original_connection() as conn:

            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(schema_name)
                )
            )

        print("Temporary cloud test schema removed")

    print("\nALL NEON TESTS PASSED!")


if __name__ == "__main__":
    run_cloud_test()