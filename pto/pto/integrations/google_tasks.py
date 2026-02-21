"""
Google Tasks API v1 integration.
Uses OAuth 2.0 with a local credentials file for authentication.
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from pto.models import Task, TaskStatus

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/tasks"]
TOKEN_PATH = Path.home() / ".pto" / "google_token.json"
CREDENTIALS_PATH = Path.home() / ".pto" / "google_credentials.json"


class GoogleTasksClient:
    """
    Wrapper around the Google Tasks REST API v1.

    On first use, opens a browser window for OAuth consent.
    Subsequent runs reuse the cached token.
    """

    def __init__(self, default_list_id: str = "@default"):
        self.default_list_id = default_list_id
        self._service = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_task(self, task: Task, list_id: Optional[str] = None) -> dict:
        """
        Insert a task into the specified list (or default list).
        Returns the Google Tasks API resource dict.
        """
        svc = self._get_service()
        target_list = list_id or self.default_list_id
        body = self._build_body(task)
        result = svc.tasks().insert(tasklist=target_list, body=body).execute()
        logger.info(
            "Created Google Task '%s' (id=%s)", result.get("title"), result.get("id")
        )
        return result

    def get_task_lists(self) -> list[dict]:
        """Return all task lists for the authenticated user."""
        svc = self._get_service()
        response = svc.tasklists().list(maxResults=20).execute()
        return response.get("items", [])

    def list_tasks(self, list_id: Optional[str] = None, show_completed: bool = True) -> list[dict]:
        """Return tasks from the given list."""
        svc = self._get_service()
        target_list = list_id or self.default_list_id
        response = (
            svc.tasks()
            .list(tasklist=target_list, showCompleted=show_completed, maxResults=100)
            .execute()
        )
        return response.get("items", [])

    def complete_task(self, task_id: str, list_id: Optional[str] = None) -> dict:
        """Mark a task as completed."""
        svc = self._get_service()
        target_list = list_id or self.default_list_id
        body = {"status": "completed"}
        result = svc.tasks().patch(tasklist=target_list, task=task_id, body=body).execute()
        logger.info("Marked Google Task %s as completed", task_id)
        return result

    def delete_task(self, task_id: str, list_id: Optional[str] = None) -> None:
        """Delete a task from the list."""
        svc = self._get_service()
        target_list = list_id or self.default_list_id
        svc.tasks().delete(tasklist=target_list, task=task_id).execute()
        logger.info("Deleted Google Task %s", task_id)

    def find_recent_duplicates(self, title: str, list_id: Optional[str] = None) -> list[dict]:
        """
        Return tasks whose title closely matches the given title
        (simple substring check on the client side).
        """
        tasks = self.list_tasks(list_id=list_id, show_completed=False)
        fragment = title[:30].lower()
        return [t for t in tasks if fragment in t.get("title", "").lower()]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_service(self):
        if self._service is not None:
            return self._service
        creds = self._load_credentials()
        self._service = build("tasks", "v1", credentials=creds)
        return self._service

    @staticmethod
    def _load_credentials() -> Credentials:
        creds = None
        if TOKEN_PATH.exists():
            creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not CREDENTIALS_PATH.exists():
                    raise FileNotFoundError(
                        f"Google OAuth credentials not found at {CREDENTIALS_PATH}. "
                        "Download your credentials.json from the Google Cloud Console "
                        f"and save it to {CREDENTIALS_PATH}."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_PATH), SCOPES
                )
                creds = flow.run_local_server(port=0)
            TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
            TOKEN_PATH.write_text(creds.to_json())
        return creds

    @staticmethod
    def _build_body(task: Task) -> dict:
        body: dict = {
            "title": task.title,
            "notes": task.description,
            "status": "needsAction",
        }
        if task.due_date:
            # Google Tasks expects RFC 3339 datetime
            due_dt = datetime.fromisoformat(task.due_date)
            due_utc = due_dt.replace(tzinfo=timezone.utc)
            body["due"] = due_utc.strftime("%Y-%m-%dT00:00:00.000Z")
        return body
