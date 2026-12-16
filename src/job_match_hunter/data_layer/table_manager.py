import os
import psycopg
from dotenv import load_dotenv
from .database import supabase_backend
import pandas as pd
from typing import Dict, List, Any

load_dotenv()

def get_table_data(
        table: str,
        columns: str
    ) -> pd.DataFrame:
    """Returns the data stored in a Supabase table.

    Args:
        table: The database table name.
        clumns: A string giving the table columns to be
            returned in the format `"column1, column2, ..."`.

    Returns:
        A pandas DataFrame containing the fetched data.
    """
    response = (
        supabase_backend.table(table)
        .select(columns)
        .execute()
    )

    return pd.DataFrame(response.data)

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
                hash TEXT NOT NULL UNIQUE,
                language DEFAULT NULL
            );
        """)

        conn.execute("""
            ALTER TABLE job_descriptions_crawler ENABLE ROW LEVEL SECURITY;
        """)

def insert_into_table_crawler(db_entries) -> None:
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

def create_dataset_table() -> None:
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

def insert_into_dataset_table(
        db_entries: List[Dict[str, Any]]
    ) -> None:
    """Inserts LLM-annotated and parsed crawler data into
    the `requirements_dataset` table.

    This table holds the data for the token classification task. This
    will be used to fine-tune a model to extract requirements from a job listing.

    Args:
        db_entries: A list of dictionaries containing the data for the table's rows.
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

            # print(f"> {cur.rowcount} new records inserted.")

def validate_dataset_annotation(
        hash: str,
        action: str,
        requirements: list[str] | None = None
) -> None:
    with psycopg.connect(
        os.environ["SUPABASE_DB_URL"],
        prepare_threshold=None
    ) as conn:
        with conn.cursor() as cur:
            if action == "v":
                cur.execute(
                    """
                    UPDATE requirements_dataset
                    SET human_verified = TRUE
                    WHERE hash = %s
                    """,
                    (hash,),
                )

            elif action == "d":
                cur.execute(
                    """
                    DELETE FROM requirements_dataset
                    WHERE hash = %s
                    """,
                    (hash,),
                )

            elif action == "u":
                if requirements is None:
                    raise ValueError("Requirements must be provided.")

                cur.execute(
                    """
                    UPDATE requirements_dataset
                    SET requirements = %s,
                        human_verified = TRUE
                    WHERE hash = %s
                    """,
                    (requirements, hash),
                )

            else:
                raise ValueError(f"Invalid action: {action!r}.")

            if cur.rowcount != 1:
                raise ValueError(f"Expected one record with hash {hash!r}.")

    print(f"> Action {action!r} successful for hash {hash!r}")

def update_language_value_crawler(
        hash: str,
        language: str
) -> None:
    with psycopg.connect(
        os.environ["SUPABASE_DB_URL"],
        prepare_threshold=None
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE job_descriptions_crawler
                SET language = %s
                WHERE hash = %s
                """,
                (language, hash,),
            )

            if cur.rowcount != 1:
                raise ValueError(f"No record found with hash {hash!r}.")

def get_annotated_data_4_validation() -> pd.DataFrame:
    """
    """
    response = (
        supabase_backend.table("requirements_dataset")
        .select('hash, job_listing, requirements')
        .is_("human_verified", False)
        .execute()
    )

    return pd.DataFrame(response.data)