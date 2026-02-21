"""
Core orchestration logic — ties all subsystems together.

Flow:
  1. Hotkey fires → OverlayWindow shows with captured text.
  2. User confirms → LLM processes text → produces Task list.
  3. Duplicate check runs against local DB + remote APIs.
  4. SmartFormWindow shows for user review / editing.
  5. User confirms → tasks saved to SQLite then pushed to Jira / Google Tasks.
  6. Offline: tasks saved as 'pending' and synced when connectivity returns.
"""

import logging
import threading
from typing import Optional

from pto.config import load_config
from pto.integrations.jira_client import JiraClient
from pto.integrations.google_tasks import GoogleTasksClient
from pto.llm.bedrock import BedrockLLMClient
from pto.models import Destination, Task, TaskStatus
from pto.storage import (
    find_recent_duplicates,
    get_pending_tasks,
    init_db,
    log_sync,
    save_task,
    update_task,
)
from pto.ui.overlay import OverlayWindow
from pto.ui.smart_form import SmartFormWindow
from pto.ui.dashboard import DashboardWindow

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Central coordinator.  Instantiate once at startup; call .run() to
    enter the event loop.
    """

    def __init__(self):
        self._cfg = load_config()
        self._llm: Optional[BedrockLLMClient] = None
        self._jira: Optional[JiraClient] = None
        self._gtasks: Optional[GoogleTasksClient] = None
        self._jira_projects: list[str] = []
        self._dashboard: Optional[DashboardWindow] = None

    # ------------------------------------------------------------------
    # Startup
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Initialise subsystems, start hotkey listener, open dashboard."""
        init_db()
        self._init_llm()
        self._init_integrations()
        self._sync_pending()     # Flush any offline-queued tasks on startup

        # Start hotkey listener in background
        from pto.hotkey import HotkeyListener
        listener = HotkeyListener(callback=self._on_hotkey)
        listener.start()

        # Open dashboard (blocking main thread)
        self._dashboard = DashboardWindow(
            on_new_task=self._open_overlay_blank,
            on_sync=self._sync_pending,
            refresh_interval=self._cfg.get("dashboard", {}).get("refresh_interval", 30),
        )
        self._dashboard.show()

        listener.stop()

    # ------------------------------------------------------------------
    # Hotkey → Overlay
    # ------------------------------------------------------------------

    def _on_hotkey(self, captured_text: str) -> None:
        """Called from the HotkeyListener thread when Win+X fires."""
        logger.debug("Hotkey callback: %d chars captured", len(captured_text))
        overlay = OverlayWindow(
            on_submit=self._on_text_submitted,
            initial_text=captured_text,
        )
        overlay.show_threaded()

    def _open_overlay_blank(self) -> None:
        overlay = OverlayWindow(on_submit=self._on_text_submitted, initial_text="")
        overlay.show_threaded()

    # ------------------------------------------------------------------
    # LLM processing
    # ------------------------------------------------------------------

    def _on_text_submitted(self, raw_text: str) -> None:
        """Called when the user confirms the overlay — runs in a daemon thread."""
        logger.info("Processing text (%d chars) via LLM…", len(raw_text))

        if self._llm is None:
            # Offline / unconfigured: create a placeholder task
            tasks = [self._placeholder_task(raw_text)]
        else:
            response = self._llm.process_text(raw_text, jira_projects=self._jira_projects)
            if response.error:
                logger.error("LLM error: %s", response.error)
                tasks = [self._placeholder_task(raw_text)]
            else:
                tasks = response.tasks

        if not tasks:
            logger.warning("LLM returned no tasks for input: %s", raw_text[:80])
            return

        # Duplicate detection
        duplicates = self._check_duplicates(tasks)

        # Show smart form for review
        form = SmartFormWindow(
            tasks=tasks,
            on_confirm=self._on_tasks_confirmed,
            duplicates=duplicates,
        )
        form.show_threaded()

    # ------------------------------------------------------------------
    # Smart Form → Persistence + Push
    # ------------------------------------------------------------------

    def _on_tasks_confirmed(self, tasks: list[Task]) -> None:
        """Called when user approves tasks in the SmartForm."""
        for task in tasks:
            task_id = save_task(task)
            task.id = task_id
            self._push_task(task)

        # Refresh dashboard
        if self._dashboard:
            self._dashboard.refresh()

    def _push_task(self, task: Task) -> None:
        """Attempt to push a task to its destination; queue on failure."""
        try:
            if task.destination == Destination.JIRA:
                self._push_to_jira(task)
            elif task.destination == Destination.GOOGLE_TASKS:
                self._push_to_google(task)
            else:
                # Uncertain — save locally; user can re-route from dashboard
                logger.info("Task '%s' is Uncertain; saved locally only.", task.title)
                task.status = TaskStatus.PENDING
                update_task(task)
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to push task '%s': %s", task.title, exc)
            task.status = TaskStatus.FAILED
            update_task(task)
            log_sync(task.id, "push", "failed", str(exc))

    def _push_to_jira(self, task: Task) -> None:
        if self._jira is None:
            raise RuntimeError("Jira client not initialised (check config)")
        data = self._jira.create_issue(task)
        key = data.get("key", "")
        task.remote_id = key
        task.remote_url = f"{self._cfg['jira']['base_url']}/browse/{key}"
        task.status = TaskStatus.SYNCED
        update_task(task)
        log_sync(task.id, "create_jira", "success", key)
        logger.info("Pushed to Jira: %s", key)

    def _push_to_google(self, task: Task) -> None:
        if self._gtasks is None:
            raise RuntimeError("Google Tasks client not initialised (check config)")
        data = self._gtasks.create_task(task)
        task.remote_id = data.get("id", "")
        task.remote_url = data.get("webViewLink", "")
        task.status = TaskStatus.SYNCED
        update_task(task)
        log_sync(task.id, "create_google", "success", task.remote_id)
        logger.info("Pushed to Google Tasks: %s", task.remote_id)

    # ------------------------------------------------------------------
    # Sync pending (offline queue)
    # ------------------------------------------------------------------

    def _sync_pending(self) -> None:
        """Retry all tasks stuck in 'pending' or 'failed' state."""
        pending = get_pending_tasks()
        if not pending:
            return
        logger.info("Syncing %d pending task(s)…", len(pending))
        for task in pending:
            self._push_task(task)
        if self._dashboard:
            self._dashboard.refresh()

    # ------------------------------------------------------------------
    # Duplicate detection
    # ------------------------------------------------------------------

    def _check_duplicates(self, tasks: list[Task]) -> dict[int, list]:
        """Return a mapping of task index → list of potential duplicate dicts."""
        result: dict[int, list] = {}
        for idx, task in enumerate(tasks):
            dups = find_recent_duplicates(task.title, task.destination.value)
            if dups:
                result[idx] = [{"id": d.id, "title": d.title} for d in dups]
        return result

    # ------------------------------------------------------------------
    # Subsystem initialisation
    # ------------------------------------------------------------------

    def _init_llm(self) -> None:
        llm_cfg = self._cfg.get("llm", {})
        if not llm_cfg:
            logger.warning("No [llm] section in config; LLM disabled.")
            return
        try:
            self._llm = BedrockLLMClient(
                model_id=llm_cfg.get("model_id", "anthropic.claude-3-sonnet-20240229-v1:0"),
                region=llm_cfg.get("region", "us-east-1"),
                max_tokens=llm_cfg.get("max_tokens", 2048),
                temperature=llm_cfg.get("temperature", 0.1),
            )
            logger.info("LLM initialised: %s", llm_cfg.get("model_id"))
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to initialise LLM: %s", exc)

    def _init_integrations(self) -> None:
        jira_cfg = self._cfg.get("jira", {})
        if jira_cfg.get("base_url") and jira_cfg.get("api_token"):
            try:
                self._jira = JiraClient(
                    base_url=jira_cfg["base_url"],
                    email=jira_cfg["email"],
                    api_token=jira_cfg["api_token"],
                    default_project=jira_cfg.get("default_project", ""),
                    issue_type=jira_cfg.get("issue_type", "Task"),
                )
                self._jira_projects = self._jira.get_project_keys()
                logger.info("Jira initialised; projects: %s", self._jira_projects)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Jira init failed (Jira push disabled): %s", exc)

        google_cfg = self._cfg.get("google_tasks", {})
        if google_cfg.get("enabled", False):
            try:
                self._gtasks = GoogleTasksClient(
                    default_list_id=google_cfg.get("default_list_id", "@default"),
                )
                logger.info("Google Tasks initialised")
            except Exception as exc:  # noqa: BLE001
                logger.warning("Google Tasks init failed: %s", exc)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _placeholder_task(raw_text: str) -> Task:
        """Create a minimal task when the LLM is unavailable."""
        title = raw_text.strip().splitlines()[0][:80] if raw_text.strip() else "New Task"
        return Task(
            title=title,
            description=raw_text.strip(),
            needs_clarification=True,
            clarification_query="LLM unavailable — please fill in the details manually.",
        )
