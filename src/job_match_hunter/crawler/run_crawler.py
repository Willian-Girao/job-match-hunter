import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

def run_jobsearchapi_crawler(query: str) -> None:
    """
    """
    from .jobsearchapi_crawler import search_jobs

    # Create database table.

    _create_db_table()

    # Crawl through the API and filter viable job descriptions.

    db_entries = search_jobs(query=query)

    # Insert found job descriptions in the database table.
    
    print("> inserting processed results to database...")
    _insert_into_table(db_entries)

def _create_db_table() -> None:
    """Creates the table in Supabase that holds the raw
    data gathered by the crawler.

    https://supabase.com/docs/guides/database/connecting-to-postgres
    https://www.psycopg.org/psycopg3/docs/api/connections.html#psycopg.Connection
    """
    with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as conn:
        # `IF NOT EXISTS` allows to run this repeatedly without recreating the table.
        # `UNIQUE` prevents duplicate hashes.
        # Row Level Security protects the table from unauthorized API access.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS job_descriptions_crawler (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                source TEXT NOT NULL,
                query TEXT NOT NULL,
                raw_html TEXT NOT NULL,
                hash TEXT NOT NULL UNIQUE
            );
        """)

        conn.execute("""
            ALTER TABLE job_descriptions_crawler ENABLE ROW LEVEL SECURITY;
        """)

def _insert_into_table(db_entries):
    """Inserts data gathered by the crawler into the raw
    dataset table.

    https://www.psycopg.org/psycopg3/docs/api/cursors.html#
    https://www.psycopg.org/psycopg3/docs/api/cursors.html#psycopg.Cursor.executemany
    https://www.psycopg.org/psycopg3/docs/api/cursors.html#psycopg.Cursor.rowcount
    https://www.postgresql.org/docs/current/sql-insert.html#SQL-ON-CONFLICT
    """
    with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO job_descriptions_crawler (
                    source, query, raw_html, hash
                )
                VALUES (
                    %(source)s, %(query)s, %(raw_html)s, %(hash)s
                )
                ON CONFLICT (hash) DO NOTHING;
                """,
                db_entries,
            )

            print(f"> {cur.rowcount} new records inserted.")