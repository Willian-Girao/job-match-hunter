from typing import List
import re

def clean_requirements(requirements: List[str]) -> List[str]:
    """
    """
    formatted_reqs = []

    for req in requirements:
        formatted_reqs.append(format_string(req))
        # TODO need to validate that the cleaned string can still
        #      be found within the original text.

    return formatted_reqs

def format_string(requirement: str) -> str:
    # Remove `-` indicating list items and `.` at the end of strings.
    formatted = re.sub(r"^\s*(-\s)+|.$", "", requirement)
    return formatted.strip()

