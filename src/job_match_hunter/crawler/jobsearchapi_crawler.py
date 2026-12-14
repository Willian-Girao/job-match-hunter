import requests
import hashlib
import math
from job_match_hunter.ingestion.html import crawler_html_parser
from typing import Any, Tuple, Dict, List

def search_jobs(
    query: str,
    timeout: int = 30,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """ Retrieve all pages of job listings from the JobSearch API. 

    The documentation for the API can be found at `https://jobsearch.api.jobtechdev.se/`.

    Args:
        query: Free-text query used to search for job listings.
        timeout: Timeout in seconds for blocking network operations.

    Returns:
        List[Dict[str, Any]]: A a list of job description records 
            that passed the filtering criteria. Each record contains 
            the following fields:

            - source: URL of the API endpoint used to retrieve the listing.
            - query: Search query used to retrieve the listing.
            - raw_html: Original HTML description stored as a string.
            - hash: SHA-256 hexadecimal digest of the UTF-8 encoded HTML
            description.

    Raises:
        ValueError: Empty string provided as `query` argument or request to API returns an error message.
    """
    if len(query) ==0:
        raise ValueError("Empty string provided as `search_term` argument.")

    # Requesting search results.

    db_entries = []
    offset = 0
    total_results = math.inf

    # Make request and loop over all returned intems (pagination).
    while offset < total_results:
        job_descriptions_, total_results = _send_search_requests(query, limit, offset, timeout)
        print(f"> crawling with query '{query}', {total_results} total results , {len(db_entries)} processed...", end='\r', flush=True)
        db_entries.extend(job_descriptions_)
        offset += limit

    print(f"> crawling with query '{query}', {total_results} total results , {len(db_entries)} processed...", end='\r', flush=True)

    return db_entries

def _send_search_requests(
        query: str,
        limit: int,
        offset: int,
        timeout: int
) -> Tuple[List[Dict[str, Any]], int]:
    """
    Retrieve a single page of job listings from the JobSearch API and prepare
    job description records for database insertion. Parse each HTML description
    to assess its suitability as a training sample, discarding descriptions
    containing fewer than nine non-empty lines. Compute a SHA-256 hash of each
    accepted HTML description to facilitate deduplication.

    API documentation: https://jobsearch.api.jobtechdev.se/

    Args:
        query: Free-text query used to search for job listings.
        limit: Maximum number of job listings to retrieve per request.
        offset: Number of search results to skip before retrieving listings.
        timeout: Timeout in seconds for blocking network operations.

    Returns:
        Tuple[List[Dict[str, Any]], int]: A tuple containing a list of job
            description records that passed the filtering criteria and the
            total number of matching job listings reported by the API before
            filtering. Each record contains the following fields:

            - source: URL of the API endpoint used to retrieve the listing.
            - query: Search query used to retrieve the listing.
            - raw_html: Original HTML description stored as a string.
            - hash: SHA-256 hexadecimal digest of the UTF-8 encoded HTML
            description.

    Raises:
        requests.exceptions.HTTPError: If the API returns an unsuccessful HTTP status.
        requests.exceptions.Timeout: If the request times out.
        requests.exceptions.ConnectionError: If a connection error occurs.
    """
    jobsearchapi = "https://jobsearch.api.jobtechdev.se/search"
    job_descriptions = []

    # Retrieve a single page of job listings from the JobSearch API.
    response = requests.get(
        jobsearchapi,
        params={
            "q": query,
            "limit": limit,
            "offset": offset,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    jobs_data = response.json()["hits"]

    # Parse HTML (text extraction).
    for job in jobs_data:
        html = job["description"]["text_formatted"]
        text = crawler_html_parser(
            html=html
        )

        # Checking if returned HTML has enough lines for it to be considered
        # a good traning sample.
        lines = [line for line in text.splitlines() if line.strip()]
        good_example = True if len(lines) > 8 else False

        if not good_example:
            continue

        # Save for database record.
        job_descriptions.append({
            'source': jobsearchapi,
            'query': query,
            'raw_html': html,
            'hash': hashlib.sha256(html.encode('utf-8')).hexdigest()
        })

    total_results = response.json()["total"]["value"]

    return job_descriptions, total_results