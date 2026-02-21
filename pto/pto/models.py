"""
Data models for the Personal Task Orchestrator.
Mirrors the JSON schema defined in the PRD.
"""

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Optional


class Destination(str, Enum):
    JIRA = "Jira"
    GOOGLE_TASKS = "Google Tasks"
    UNCERTAIN = "Uncertain"


class Priority(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class TaskStatus(str, Enum):
    PENDING = "pending"
    SYNCED = "synced"
    FAILED = "failed"
    COMPLETED = "completed"
    DELETED = "deleted"


@dataclass
class Task:
    title: str
    description: str
    destination: Destination = Destination.UNCERTAIN
    due_date: Optional[str] = None          # YYYY-MM-DD
    priority: Priority = Priority.MEDIUM
    needs_clarification: bool = False
    clarification_query: str = ""

    # Internal tracking fields (not part of LLM schema)
    id: Optional[int] = None
    status: TaskStatus = TaskStatus.PENDING
    remote_id: Optional[str] = None         # Jira issue key or Google task ID
    remote_url: Optional[str] = None
    created_at: Optional[str] = None
    raw_input: str = ""

    def to_llm_dict(self) -> dict:
        """Serialize to the JSON schema the LLM produces/consumes."""
        return {
            "title": self.title,
            "description": self.description,
            "destination": self.destination.value,
            "due_date": self.due_date or "",
            "priority": self.priority.value,
            "needs_clarification": self.needs_clarification,
            "clarification_query": self.clarification_query,
        }

    @classmethod
    def from_llm_dict(cls, data: dict, raw_input: str = "") -> "Task":
        """Deserialize from LLM JSON output."""
        destination_str = data.get("destination", "Uncertain")
        try:
            destination = Destination(destination_str)
        except ValueError:
            destination = Destination.UNCERTAIN

        priority_str = data.get("priority", "Medium")
        try:
            priority = Priority(priority_str)
        except ValueError:
            priority = Priority.MEDIUM

        return cls(
            title=data.get("title", ""),
            description=data.get("description", ""),
            destination=destination,
            due_date=data.get("due_date") or None,
            priority=priority,
            needs_clarification=bool(data.get("needs_clarification", False)),
            clarification_query=data.get("clarification_query", ""),
            raw_input=raw_input,
        )


@dataclass
class LLMResponse:
    tasks: list[Task] = field(default_factory=list)
    raw_json: str = ""
    error: Optional[str] = None
