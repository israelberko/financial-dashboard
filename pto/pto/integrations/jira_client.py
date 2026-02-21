"""
Jira REST API v3 integration.
Handles task creation, status updates, and project metadata fetching.
"""

import logging
from typing import Optional
from urllib.parse import urljoin

import requests
from requests.auth import HTTPBasicAuth

from pto.models import Priority, Task, TaskStatus

logger = logging.getLogger(__name__)

# Jira priority name mapping
_PRIORITY_MAP = {
    Priority.HIGH: "High",
    Priority.MEDIUM: "Medium",
    Priority.LOW: "Low",
}


class JiraClient:
    """
    Thin wrapper around the Jira REST API v3.

    Instantiate with credentials from config.yaml:

        client = JiraClient(
            base_url="https://yourorg.atlassian.net",
            email="you@example.com",
            api_token="...",
            default_project="ENG",
        )
    """

    def __init__(
        self,
        base_url: str,
        email: str,
        api_token: str,
        default_project: str,
        issue_type: str = "Task",
    ):
        self.base_url = base_url.rstrip("/")
        self.default_project = default_project
        self.issue_type = issue_type
        self._auth = HTTPBasicAuth(email, api_token)
        self._session = requests.Session()
        self._session.auth = self._auth
        self._session.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_issue(self, task: Task, project_key: Optional[str] = None) -> dict:
        """
        Create a Jira issue from a Task.
        Returns the Jira API response dict (contains 'key', 'id', 'self').
        Raises requests.HTTPError on failure.
        """
        project = project_key or self.default_project
        payload = self._build_payload(task, project)
        url = self._url("/rest/api/3/issue")

        resp = self._session.post(url, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        logger.info("Created Jira issue %s for task '%s'", data.get("key"), task.title)
        return data

    def get_projects(self) -> list[dict]:
        """Return a list of accessible Jira projects (id, key, name)."""
        url = self._url("/rest/api/3/project")
        resp = self._session.get(url, timeout=10)
        resp.raise_for_status()
        projects = resp.json()
        return [{"id": p["id"], "key": p["key"], "name": p["name"]} for p in projects]

    def get_project_keys(self) -> list[str]:
        return [p["key"] for p in self.get_projects()]

    def search_recent_issues(self, title_fragment: str, project: str, hours: int = 24) -> list[dict]:
        """
        Search Jira for issues with a similar title created in the last N hours.
        Used for duplicate detection.
        """
        jql = (
            f'project = "{project}" '
            f'AND summary ~ "{title_fragment[:40]}" '
            f'AND created >= "-{hours}h" '
            f'ORDER BY created DESC'
        )
        url = self._url("/rest/api/3/search")
        resp = self._session.get(
            url,
            params={"jql": jql, "fields": "summary,status,created", "maxResults": 5},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json().get("issues", [])

    def transition_issue(self, issue_key: str, transition_name: str) -> None:
        """Move an issue to a new status by transition name."""
        transitions_url = self._url(f"/rest/api/3/issue/{issue_key}/transitions")
        resp = self._session.get(transitions_url, timeout=10)
        resp.raise_for_status()
        transitions = resp.json().get("transitions", [])
        target = next(
            (t for t in transitions if t["name"].lower() == transition_name.lower()),
            None,
        )
        if target is None:
            raise ValueError(
                f"Transition '{transition_name}' not found for {issue_key}. "
                f"Available: {[t['name'] for t in transitions]}"
            )
        resp = self._session.post(
            transitions_url,
            json={"transition": {"id": target["id"]}},
            timeout=10,
        )
        resp.raise_for_status()
        logger.info("Transitioned %s to '%s'", issue_key, transition_name)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _url(self, path: str) -> str:
        return urljoin(self.base_url, path)

    def _build_payload(self, task: Task, project: str) -> dict:
        fields: dict = {
            "project": {"key": project},
            "summary": task.title,
            "issuetype": {"name": self.issue_type},
            "priority": {"name": _PRIORITY_MAP.get(task.priority, "Medium")},
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": task.description}],
                    }
                ],
            },
        }
        if task.due_date:
            fields["duedate"] = task.due_date
        return {"fields": fields}
