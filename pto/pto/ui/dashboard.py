"""
Unified Dashboard — single view consolidating tasks from Jira and Google Tasks.

Features:
  - Timeline view sorted by urgency / due date.
  - Status colour coding (pending / synced / failed / completed).
  - Deep-link buttons to open tasks in their native web interfaces.
  - Manual sync / refresh button.
  - Live bi-directional update: polling loop refreshes every N seconds.
"""

import logging
import threading
import tkinter as tk
import webbrowser
from tkinter import ttk
from typing import Callable

from pto.models import Destination, Priority, Task, TaskStatus
from pto.storage import get_all_tasks

logger = logging.getLogger(__name__)

# ── palette ──────────────────────────────────────────────────────────────────
BG = "#1e1e2e"
SURFACE = "#24273a"
SURFACE2 = "#313244"
FG = "#cdd6f4"
ACCENT = "#89b4fa"
GREEN = "#a6e3a1"
YELLOW = "#f9e2af"
RED = "#f38ba8"
MUTED = "#6c7086"
BORDER = "#45475a"

STATUS_COLORS = {
    TaskStatus.PENDING: YELLOW,
    TaskStatus.SYNCED: GREEN,
    TaskStatus.FAILED: RED,
    TaskStatus.COMPLETED: MUTED,
    TaskStatus.DELETED: MUTED,
}

DEST_ICONS = {
    Destination.JIRA: "🔷",
    Destination.GOOGLE_TASKS: "🟢",
    Destination.UNCERTAIN: "❓",
}

PRIORITY_ICONS = {
    Priority.HIGH: "🔴",
    Priority.MEDIUM: "🟡",
    Priority.LOW: "🟢",
}


class DashboardWindow:
    """
    Main dashboard window.

    :param on_new_task:       Called when user clicks "+ New Task".
    :param on_sync:           Called when user clicks "Sync Now".
    :param refresh_interval:  Seconds between automatic data refreshes (0 = off).
    """

    WIDTH = 900
    HEIGHT = 620

    def __init__(
        self,
        on_new_task: Callable[[], None] | None = None,
        on_sync: Callable[[], None] | None = None,
        refresh_interval: int = 30,
    ):
        self._on_new_task = on_new_task
        self._on_sync = on_sync
        self._refresh_interval = refresh_interval
        self._root: tk.Tk | None = None
        self._tree: ttk.Treeview | None = None
        self._status_lbl: tk.Label | None = None
        self._tasks: list[Task] = []
        self._refresh_job = None

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def show(self) -> None:
        self._root = tk.Tk()
        self._apply_styles()
        self._build_ui()
        self._center_window()
        self._load_tasks()
        if self._refresh_interval > 0:
            self._schedule_refresh()
        self._root.mainloop()

    def show_threaded(self) -> threading.Thread:
        t = threading.Thread(target=self.show, daemon=True)
        t.start()
        return t

    def refresh(self) -> None:
        """Reload task list from the local DB (thread-safe)."""
        if self._root:
            self._root.after(0, self._load_tasks)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _apply_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=SURFACE, foreground=FG,
                        fieldbackground=SURFACE, rowheight=32,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=SURFACE2, foreground=ACCENT,
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", ACCENT)],
                  foreground=[("selected", BG)])
        style.configure("TCombobox", fieldbackground=SURFACE2, background=SURFACE2,
                        foreground=FG)
        style.configure("Vertical.TScrollbar", background=SURFACE2,
                        troughcolor=BG, arrowcolor=FG)

    def _build_ui(self) -> None:
        root = self._root
        root.title("PTO — Task Dashboard")
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", root.destroy)

        # ── Top bar ───────────────────────────────────────────────────
        topbar = tk.Frame(root, bg=SURFACE, pady=10)
        topbar.pack(fill="x")

        tk.Label(
            topbar, text="⚡ Personal Task Orchestrator",
            bg=SURFACE, fg=ACCENT, font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=16)

        # Filter controls
        filter_frame = tk.Frame(topbar, bg=SURFACE)
        filter_frame.pack(side="left", padx=24)

        tk.Label(filter_frame, text="Filter:", bg=SURFACE, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")

        self._filter_dest = tk.StringVar(value="All")
        dest_filter = ttk.Combobox(
            filter_frame, textvariable=self._filter_dest,
            values=["All", "Jira", "Google Tasks", "Uncertain"],
            state="readonly", width=14,
        )
        dest_filter.pack(side="left", padx=(4, 8))
        dest_filter.bind("<<ComboboxSelected>>", lambda e: self._apply_filter())

        self._filter_status = tk.StringVar(value="All")
        status_filter = ttk.Combobox(
            filter_frame, textvariable=self._filter_status,
            values=["All", "pending", "synced", "failed", "completed"],
            state="readonly", width=12,
        )
        status_filter.pack(side="left")
        status_filter.bind("<<ComboboxSelected>>", lambda e: self._apply_filter())

        # Action buttons
        btn_frame = tk.Frame(topbar, bg=SURFACE)
        btn_frame.pack(side="right", padx=16)

        tk.Button(
            btn_frame, text="↻ Sync Now", bg=SURFACE2, fg=FG,
            bd=0, padx=10, pady=4, cursor="hand2",
            font=("Segoe UI", 9), command=self._handle_sync,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btn_frame, text="+ New Task", bg=ACCENT, fg=BG,
            bd=0, padx=10, pady=4, cursor="hand2",
            font=("Segoe UI", 9, "bold"), command=self._handle_new_task,
        ).pack(side="left")

        # ── Task table ────────────────────────────────────────────────
        table_frame = tk.Frame(root, bg=BG)
        table_frame.pack(fill="both", expand=True, padx=16, pady=(10, 0))

        columns = ("pri", "dest", "title", "due", "status", "link")
        self._tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                  selectmode="browse")
        tree = self._tree

        tree.heading("pri", text="⚑")
        tree.heading("dest", text="Destination")
        tree.heading("title", text="Title")
        tree.heading("due", text="Due Date")
        tree.heading("status", text="Status")
        tree.heading("link", text="")

        tree.column("pri", width=36, anchor="center", stretch=False)
        tree.column("dest", width=130, anchor="w", stretch=False)
        tree.column("title", width=360, anchor="w")
        tree.column("due", width=110, anchor="center", stretch=False)
        tree.column("status", width=90, anchor="center", stretch=False)
        tree.column("link", width=60, anchor="center", stretch=False)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        tree.bind("<Double-1>", self._on_row_double_click)
        tree.bind("<Return>", self._on_row_double_click)

        # ── Status bar ────────────────────────────────────────────────
        statusbar = tk.Frame(root, bg=SURFACE2, pady=4)
        statusbar.pack(fill="x", side="bottom")
        self._status_lbl = tk.Label(
            statusbar, text="", bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8),
        )
        self._status_lbl.pack(side="left", padx=10)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def _load_tasks(self) -> None:
        self._tasks = get_all_tasks()
        self._apply_filter()
        self._set_status(f"{len(self._tasks)} task(s) loaded.")

    def _apply_filter(self) -> None:
        tree = self._tree
        tree.delete(*tree.get_children())

        dest_filter = self._filter_dest.get()
        status_filter = self._filter_status.get()

        # Sort: pending first, then by due_date ascending, NULLs last
        def sort_key(t: Task):
            status_order = {TaskStatus.PENDING: 0, TaskStatus.FAILED: 1,
                            TaskStatus.SYNCED: 2, TaskStatus.COMPLETED: 3,
                            TaskStatus.DELETED: 4}
            return (status_order.get(t.status, 99), t.due_date or "9999-99-99")

        tasks = sorted(self._tasks, key=sort_key)

        for task in tasks:
            if dest_filter != "All" and task.destination.value != dest_filter:
                continue
            if status_filter != "All" and task.status.value != status_filter:
                continue

            pri_icon = PRIORITY_ICONS.get(task.priority, "")
            dest_icon = DEST_ICONS.get(task.destination, "")
            status_color = STATUS_COLORS.get(task.status, MUTED)
            link_label = "Open ↗" if task.remote_url else ""

            iid = tree.insert(
                "", "end",
                iid=str(task.id),
                values=(
                    pri_icon,
                    f"{dest_icon} {task.destination.value}",
                    task.title,
                    task.due_date or "—",
                    task.status.value,
                    link_label,
                ),
                tags=(task.status.value,),
            )
            tree.tag_configure(task.status.value, foreground=status_color)

    def _on_row_double_click(self, event) -> None:
        tree = self._tree
        item = tree.focus()
        if not item:
            return
        values = tree.item(item, "values")
        # values = (pri, dest, title, due, status, link)
        link_label = values[5] if len(values) > 5 else ""
        if link_label and "Open" in link_label:
            task_id = int(item)
            task = next((t for t in self._tasks if t.id == task_id), None)
            if task and task.remote_url:
                webbrowser.open(task.remote_url)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _handle_new_task(self) -> None:
        if self._on_new_task:
            threading.Thread(target=self._on_new_task, daemon=True).start()

    def _handle_sync(self) -> None:
        self._set_status("Syncing…")
        if self._on_sync:
            threading.Thread(target=self._run_sync, daemon=True).start()
        else:
            self._load_tasks()

    def _run_sync(self) -> None:
        try:
            self._on_sync()
        except Exception:
            logger.exception("Sync error")
        finally:
            self.refresh()
            self._set_status("Sync complete.")

    def _schedule_refresh(self) -> None:
        self._load_tasks()
        if self._root:
            self._refresh_job = self._root.after(
                self._refresh_interval * 1000, self._schedule_refresh
            )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _center_window(self) -> None:
        root = self._root
        root.update_idletasks()
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        x = (sw - self.WIDTH) // 2
        y = (sh - self.HEIGHT) // 2
        root.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")

    def _set_status(self, msg: str) -> None:
        if self._status_lbl and self._root:
            self._root.after(0, lambda: self._status_lbl.config(text=msg))
