"""
Amazon Bedrock LLM client.
Sends the raw captured text through the PTO system prompt and parses the
structured JSON response into Task objects.
"""

import json
import logging
from datetime import date
from typing import Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from pto.models import LLMResponse, Task
from pto.llm.prompts import SYSTEM_PROMPT, build_user_message

logger = logging.getLogger(__name__)

# Default model — Claude 3 Sonnet on Bedrock.
# Override via config.yaml: llm.model_id
DEFAULT_MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"
FALLBACK_MODEL_ID = "meta.llama3-70b-instruct-v1:0"


class BedrockLLMClient:
    """Thin wrapper around the Amazon Bedrock Runtime converse API."""

    def __init__(
        self,
        model_id: str = DEFAULT_MODEL_ID,
        region: str = "us-east-1",
        max_tokens: int = 2048,
        temperature: float = 0.1,
    ):
        self.model_id = model_id
        self.max_tokens = max_tokens
        self.temperature = temperature
        self._client = boto3.client("bedrock-runtime", region_name=region)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_text(
        self,
        raw_text: str,
        jira_projects: Optional[list[str]] = None,
    ) -> LLMResponse:
        """
        Convert raw text into a list of Task objects via the LLM.

        Returns an LLMResponse; on any error the .error field is populated
        and .tasks is empty so the caller can degrade gracefully.
        """
        today = date.today().isoformat()
        user_msg = build_user_message(raw_text, today, jira_projects)

        try:
            raw_json = self._invoke(user_msg)
            return self._parse_response(raw_json, raw_text)
        except (BotoCoreError, ClientError) as exc:
            logger.error("Bedrock API error: %s", exc)
            return LLMResponse(error=str(exc))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected error during LLM call")
            return LLMResponse(error=str(exc))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _invoke(self, user_message: str) -> str:
        """Call Bedrock Converse API and return the raw text response."""
        response = self._client.converse(
            modelId=self.model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[
                {
                    "role": "user",
                    "content": [{"text": user_message}],
                }
            ],
            inferenceConfig={
                "maxTokens": self.max_tokens,
                "temperature": self.temperature,
            },
        )
        # Extract text from the converse response
        content_blocks = response["output"]["message"]["content"]
        text_parts = [b["text"] for b in content_blocks if "text" in b]
        return "".join(text_parts)

    def _parse_response(self, raw_text: str, original_input: str) -> LLMResponse:
        """Parse the model's JSON output into Task objects."""
        # Strip any accidental markdown fences the model may have added
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            # Drop first and last fence lines
            lines = [l for l in lines if not l.startswith("```")]
            cleaned = "\n".join(lines)

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.error("Failed to parse LLM JSON: %s\nRaw: %s", exc, raw_text)
            return LLMResponse(raw_json=raw_text, error=f"JSON parse error: {exc}")

        tasks_data = data.get("tasks", [])
        if not isinstance(tasks_data, list):
            return LLMResponse(
                raw_json=raw_text, error="LLM returned 'tasks' that is not a list"
            )

        tasks = []
        for item in tasks_data:
            try:
                tasks.append(Task.from_llm_dict(item, raw_input=original_input))
            except Exception as exc:  # noqa: BLE001
                logger.warning("Skipping malformed task item %s: %s", item, exc)

        return LLMResponse(tasks=tasks, raw_json=cleaned)
