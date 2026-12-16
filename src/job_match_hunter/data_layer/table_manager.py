import os
import psycopg
from dotenv import load_dotenv
from .database import supabase_backend
import pandas as pd

load_dotenv()

def create_table_4_crawler() -> None:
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

def insert_into_table_crawler(db_entries):
    """Inserts data gathered by the crawler into the raw
    dataset table.

    https://www.psycopg.org/psycopg3/docs/api/cursors.html#
    https://www.psycopg.org/psycopg3/docs/api/cursors.html#psycopg.Cursor.executemany
    https://www.psycopg.org/psycopg3/docs/api/cursors.html#psycopg.Cursor.rowcount
    https://www.postgresql.org/docs/current/sql-insert.html#SQL-ON-CONFLICT
    """
    with psycopg.connect(
        os.environ["SUPABASE_DB_URL"],
        prepare_threshold=None
    ) as conn:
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

def get_data_crawler():
    """
    """
    response = (
        supabase_backend.table('job_descriptions_crawler')
        .select("raw_html, hash")
        .execute()
    )

    return pd.DataFrame(response.data)

def create_dataset_table():
    """
    """
    with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as conn:
        # `IF NOT EXISTS` allows to run this repeatedly without recreating the table.
        # Row Level Security protects the table from unauthorized API access.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requirements_dataset (
                hash TEXT PRIMARY KEY REFERENCES job_descriptions_crawler(hash),
                annotator_prompt TEXT NOT NULL,
                job_listing TEXT NOT NULL,
                requirements TEXT[] NOT NULL,
                human_verified BOOLEAN NOT NULL DEFAULT FALSE
            );
        """)

        conn.execute("""
            ALTER TABLE requirements_dataset ENABLE ROW LEVEL SECURITY;
        """)

def insert_into_dataset_table(db_entries):
    """
    """
    with psycopg.connect(
        os.environ["SUPABASE_DB_URL"],
        prepare_threshold=None
    ) as conn:
        with conn.cursor() as cur:
            # Using the same `%(key)s` pattern regardless of the PostgreSQL data type.
            # Psycopg automatically adapts Python types to PostgreSQL types.
            cur.executemany(
                """
                INSERT INTO requirements_dataset (
                    hash, annotator_prompt, job_listing, requirements, human_verified
                )
                VALUES (
                    %(hash)s, %(annotator_prompt)s, %(job_listing)s, %(requirements)s, %(human_verified)s
                )
                ON CONFLICT (hash) DO NOTHING;
                """,
                db_entries,
            )

            print(f"> {cur.rowcount} new records inserted.")