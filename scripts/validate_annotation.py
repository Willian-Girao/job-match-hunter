from job_match_hunter.data_layer import (
    get_annotated_data_4_validation,
    validate_dataset_annotation
)
from job_match_hunter.annotation import (
    get_requirements_spans,
    show_annotations
)
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 1. Retrieve LLM-annotated data.

df = get_annotated_data_4_validation()
row_count = len(df)

print(f"> Total number of entries: {row_count}\n")

# 2. Loop through table rows with annotated data.

for idx in range(row_count):

    job_listing = df.loc[idx]["job_listing"]
    requirements = df.loc[idx]["requirements"]
    hash = df.loc[idx]["hash"]

    reqs_spans = get_requirements_spans(
        job_listing=job_listing,
        requirements=requirements
    )

    action, requirements = show_annotations(
        job_listing=job_listing,
        requirements=requirements,
        spans=reqs_spans
    )

    if action is None:
        break

    validate_dataset_annotation(
        hash=hash,
        action=action,
        requirements=requirements if action == "u" else None
    )