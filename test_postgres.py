import os
import psycopg

from dotenv import load_dotenv


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


if not DATABASE_URL:

    raise ValueError(
        "DATABASE_URL is missing from .env"
    )


try:

    with psycopg.connect(
        DATABASE_URL,
        connect_timeout=15
    ) as conn:

        with conn.cursor() as cursor:

            cursor.execute("SELECT 1")

            result = cursor.fetchone()

            assert result[0] == 1

            cursor.execute("""
                SELECT current_database()
            """)

            database = cursor.fetchone()[0]

            print("=" * 50)
            print("TECHSNAP CLOUD DATABASE")
            print("=" * 50)

            print("Database:", database)
            print("Connection: SUCCESS")
            print("PostgreSQL is ready!")

except psycopg.Error as error:

    print("Database connection failed.")
    print("Error type:", type(error).__name__)
    print("SQL state:", error.sqlstate)

    raise SystemExit(1)