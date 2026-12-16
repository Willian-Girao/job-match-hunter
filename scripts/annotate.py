from job_match_hunter.data_layer import (
    get_table_data,
    create_dataset_table,
    insert_into_dataset_table,
    update_language_value_crawler
)
from job_match_hunter.annotation import (
    RequirementAnnotator,
    clean_requirements
)
from job_match_hunter.ingestion import (
    txt_to_string,
    json_to_dict
)
from job_match_hunter.ingestion import crawler_html_parser
from job_match_hunter.clients import LLMClient
from pathlib import Path
from tqdm import tqdm
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 1. Create data base table for dataset.

create_dataset_table()

# 2. Retrieve the raw data.

df = get_table_data(
    table='job_descriptions_crawler',
    columns='raw_html, hash, language'
)
row_count = len(df)

df_dataset = get_table_data(
    table='requirements_dataset',
    columns='hash'
)
existing_hashes = list(df_dataset["hash"]) if not df_dataset.empty else []

# 3. Instantiate the LLM annotator.

prompt = "00_instruction.txt"
schema = "00_instruction.json"

promtp_path = (PROJECT_ROOT / "src" / "job_match_hunter" / "prompts" / "annotation" / prompt)
schema_path = (PROJECT_ROOT / "src" / "job_match_hunter" / "schemas" / "annotation" / schema)

annotator = RequirementAnnotator(
    client=LLMClient(model_name='deepseek/deepseek-v4.1-flash'),
    prompt=txt_to_string(txt_path=promtp_path),
    schema=json_to_dict(json_path=schema_path)
)

# 4. Build annotated data.

for row in tqdm(range(row_count), desc="annotating crawler data"):
    hash = df.loc[row]["hash"]
    language = df.loc[row]["language"]

    # Known language means entry has been sent to the annotator; this
    # skips sending an LLM request for non-english job listings.
    if type(language) != float:
        continue

    # Saving LLM call if hash already exists.
    if hash in existing_hashes:
        continue

    # Format the raw HTML into a human-readable text.
    job_listing = crawler_html_parser(
        html=df.loc[row]["raw_html"]
    )

    # Extracts text language and requirements list.
    annotation = annotator.extract_requirements(
        job_listing=job_listing
    )

    if not annotation:
        continue

    valid_sample = annotation["language"] and \
        re.search(r"english", annotation["language"].split(" ")[0].lower()) and \
            annotation["requirements"] and len(annotation["requirements"]) > 2

    # Preprocess and save data for table insertion if language is English.    
    if valid_sample:

        # Format requirements substrings.
        requirements_cleaned = clean_requirements(
            job_listing=job_listing,
            requirements=annotation["requirements"]
        )

        # Save data to the database.
        db_entries = [
            {
                "hash": hash,
                "annotator_prompt": prompt,
                "job_listing": job_listing,
                "requirements": requirements_cleaned,
                "human_verified": False
            }
        ]
        insert_into_dataset_table(db_entries=db_entries)

    # Update crawler table with job listing language.
    update_language_value_crawler(
        language=annotation["language"].split(" ")[0].lower() if annotation["language"] else None,
        hash=hash
    )