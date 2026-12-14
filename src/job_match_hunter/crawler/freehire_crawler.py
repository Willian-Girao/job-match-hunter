import requests
from bs4 import BeautifulSoup
import re
import math

def search_jobs(
    search_term: str,
    timeout: int = 30,
    limit: int = 100
) -> None:
    """

    The documentation for the freehire API can be found at https://github.com/strelov1/freehire#api.

    Args:
        search_term: String used for request listigns.
        timeout: Timeout in seconds for blocking network operations (default 30).

    Returns:
        Extracted text.

    Raises:
        ValueError: Empty string provided as `search_term` argument or request to API returns an error message.
    """
    if len(search_term) ==0:
        raise ValueError("Empty string provided as `search_term` argument.")

    # Requesting search results.

    companies = []
    offset = 0
    total_results = math.inf

    # Make request and loop over all returned intems (pagination).
    while (offset + limit <= 10000) and (offset < total_results):
        companies_, total_results = _send_search_request(search_term, limit, offset, timeout)
        companies.extend(companies_)

        offset += limit

def _send_search_request(search_term, limit, offset, timeout):
    # Make the API request.

    response = requests.get(
        "https://freehire.me/api/v1/agent/jobs/search",
        params={
            "q": search_term,
            "limit": limit,
            "offset": offset
        },
        headers={"User-Agent": "JobMatchHunter/0.1 (mailto:wsoaresgirao@gmail.com)"}, # TODO - this needs to be in the .env
        timeout=timeout,
    )
    response.raise_for_status()

    if "error" in response.json():
        raise ValueError(response.json()["error"])
    
    jobs = response.json()["data"]
    companies = []

    # Parse HTML (text extraction).
    for i, job in enumerate(jobs):
        text = _parse_html(html=job["description"])

        lines = [line for line in text.splitlines() if line.strip()]
        good_example = True if len(lines) > 8 else False

        if not good_example:
            # bad text encounterd
            continue

        companies.append(job["company"])

    total_results = response.json()["meta"]["total"]

    return companies, total_results
        
def _parse_html(html: str) -> str:
    """
    Convert HTML into plain text while preserving paragraph breaks,
    section headings, and bullet points.

    Remove non-content elements and normalize excessive whitespace.
    """

    soup = BeautifulSoup(html, features="html.parser")

    # Remove elements that do not contribute to the visible text.
    for element in soup.find_all([
        "script", "style", "noscript", "svg", "iframe", "template"
    ]):
        element.decompose()

    # Separate block-level elements with newlines.
    for element in soup.find_all([
        "p", "div", "section", "article", "header", "footer",
        "blockquote", "ul", "ol", "dl", "dt", "dd", "tr",
        "address", "main", "aside", "figure", "figcaption",
    ]):
        element.insert_before("\n")
        element.insert_after("\n")

    # Separate explicit section headings with blank lines.
    for element in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        element.insert_before("\n\n")
        element.insert_after("\n\n")

    # Convert explicit HTML line breaks into newlines.
    for element in soup.find_all(["br", "hr"]):
        element.replace_with("\n")

    # Put each list item on its own line with a bullet point.
    for element in soup.find_all("li"):
        element.insert_before("- ")
        element.insert_after("\n")

    # Separate table cells.
    for element in soup.find_all(["td", "th"]):
        element.insert_after(" ")

    # Extract plain text.
    text = soup.get_text()

    # Normalize horizontal whitespace, including non-breaking spaces.
    text = re.sub(r"[^\S\n]+", " ", text)

    # Remove whitespace around newlines.
    text = re.sub(r" *\n *", "\n", text)

    # Keep bullet points attached to their corresponding text.
    text = re.sub(r"(?m)^-\n+", "- ", text)

    # Limit consecutive newlines to two.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()