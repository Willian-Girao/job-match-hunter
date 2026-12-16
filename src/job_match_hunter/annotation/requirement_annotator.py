from typing import Dict
from job_match_hunter.clients import LLMClient
import json

class RequirementAnnotator:
    """
    """
    def __init__(self, client: LLMClient, prompt: str, schema: dict):
        self.client = client
        self.prompt = prompt
        self.schema = schema

    def extract_requirements(self, job_listing: str) -> Dict[str, str]:
        """...

        Args:
            job_listing: The text of job listing retrieved by the crawler.

        Returns:
           ... 
        """

        messages = [
            {
                "role": "system",
                "content": self.prompt
            },
            {
                "role": "user",
                "content": job_listing
            }
        ]

        # TODO need to handle `messages` exceeding model's
        #      context window.

        finish_reason, content = self.client.send_request(
            messages=messages,
            schema=self.schema,
        )

        if finish_reason == 'stop':
            return json.loads(content)
        else:
            return None