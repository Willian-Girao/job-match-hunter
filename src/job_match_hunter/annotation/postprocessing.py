from typing import List, Tuple
import re

def clean_requirements(
        job_listing: str,
        requirements: List[str]
    ) -> List[str]:
    """Formats substrings from `job_listing` representing the
    listed requirements.

    The formatting removes list indicators `-` at the beginning
    and `.` at the end of strings.

    Args:
        job_listing: The job listing text extracted from the raw HTML.
        requirements: Substrings from `job_listing` recognized as listed
                requirements.

    Returns:
        A list with the formatted requirements strings.
    """
    formatted_reqs = []

    for req in requirements:
        if req not in job_listing:
            raise ValueError(f"Requirement not found in job listing: {req!r}")

        fmtd_req = _format_string(req)

        if not fmtd_req or fmtd_req not in req:
            raise ValueError(
                f"Formatted requirement is empty or no longer a substring "
                f"of the original: {req!r} -> {fmtd_req!r}"
            )

        formatted_reqs.append(fmtd_req)        

    return formatted_reqs

def get_requirements_spans(
        job_listing: str,
        requirements: List[str]
    ) -> List[Tuple[int, int]]:
    """Finds the beging and end indexes of each requirement
    substring from `job_listing` representing a listed requirement.

    Args:
        job_listing: The job listing text extracted from the raw HTML.
        requirements: Substrings from `job_listing` recognized as listed
                requirements.

    Returns:
        A list with the spans for each requirement substring of the
        form `(start, end)`.
    """
    req_spans = []

    for req in requirements:
        if req not in job_listing:
            raise ValueError(f"Requirement not found in job listing: {req!r}")
        
        start = job_listing.index(req)
        end = start + len(req)

        if start == end:
            raise ValueError(f"Requirement span not found in job listing: {req!r} with span ({start}, {end}).")
        
        req_spans.append((start, end))

    if len(req_spans) != len(list(set(req_spans))):
        raise ValueError("A duplicated span tuple has been encountered.\n")

    return req_spans

def _format_string(requirement: str) -> str:
    # Remove `-` at the beginning and `.` `:` at the end of a string.
    formatted = re.sub(r"^\s*(?:-\s+)+|\.\s*$|\:\s*$", "", requirement)
    return formatted.strip()