from job_match_hunter.data_layer import (
    get_data_crawler,
    create_dataset_table,
    insert_into_dataset_table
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

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 0. Create data base table for dataset.

create_dataset_table()

# 1. Retrieve the raw data.

df = get_data_crawler()
idx = 47

job_listing = crawler_html_parser(html=df.loc[idx]["raw_html"])

# 2. Instantiate the LLM annotator.

prompt = "00_instruction.txt"
schema = "00_instruction.json"

promtp_path = (PROJECT_ROOT / "src" / "job_match_hunter" / "prompts" / "annotation" / prompt)
schema_path = (PROJECT_ROOT / "src" / "job_match_hunter" / "schemas" / "annotation" / schema)

annotator = RequirementAnnotator(
    client=LLMClient(model_name='deepseek/deepseek-v4.1-flash'),
    prompt=txt_to_string(txt_path=promtp_path),
    schema=json_to_dict(json_path=schema_path)
)

annotation = annotator.extract_requirements(
    job_listing=job_listing
)

print(job_listing)

print('\n---------------------------------------\n')

print("language: ", annotation["language"])
print("requirements: ")
for req in annotation["requirements"]:
    print(req)

# 3. Build annotated dataset.

print('\n---------------------------------------\n')

cleaned_reqs = clean_requirements(annotation["requirements"])
for req in cleaned_reqs:
    print(req)

db_entries = [
    {
        "hash": df.loc[idx]["hash"],
        "annotator_prompt": prompt,
        "job_listing": job_listing,
        "requirements": cleaned_reqs,
        "human_verified": False
    }
]

insert_into_dataset_table(db_entries)


