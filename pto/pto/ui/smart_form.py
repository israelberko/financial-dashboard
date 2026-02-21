"""
Smart Form — pre-filled review dialog shown after LLM processing.

Features:
  - Title & Description fields pre-filled with LLM-refined content.
  - Destination toggle (Jira / Google Tasks) with AI-suggested default.
  - Due date picker (calendar or text entry).
  - Priority selector.
  - Ready / Needs Clarification status badge.
  - Clarification question displayed prominently when needed.
  - Duplicate warning banner when a similar recent task is detected.
  - Multi-task support: one tab per split task.
"""

import logging
import threading
import tkinter as tk
from tkinter import ttk
from typing import Callable
from datetime import date

from pto.models import Destination, Priority, Task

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

DEST_COLORS = {
    Destination.JIRA: "#74c7ec",
    Destination.GOOGLE_TASKS: GREEN,
    Destination.UNCERTAIN: YELLOW,
}

PRIORITY_COLORS = {
    Priority.HIGH: RED,
    Priority.MEDIUM: YELLOW,
    Priority.LOW: GREEN,
}


class SmartFormWindow:
    """
    Shows one or more task review cards (one per split task from the LLM).

    :param tasks:        List of Task objects from the LLM.
    :param on_confirm:   Called with (approved_tasks: list[Task]) when the
                         user clicks "Send to Destinations".
    :param duplicates:   Map of task index → list of duplicate task dicts.
    """

    WIDTH = 620
    BASE_HEIGHT = 560

    def __init__(
        self,
        tasks: list[Task],
        on_confirm: Callable[[list[Task]], None],
        duplicates: dict[int, list] | None = None,
    ):
        self._tasks = tasks
        self._on_confirm = on_confirm
        self._duplicates = duplicates or {}
        self._root: tk.Tk | None = None
        # Per-task widget state holders
        self._vars: list[dict] = []

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def show(self) -> None:
        self._root = tk.Tk()
        self._build_ui()
        self._center_window()
        self._root.mainloop()

    def show_threaded(self) -> threading.Thread:
        t = threading.Thread(target=self.show, daemon=True)
        t.start()
        return t

    def close(self) -> None:
        if self._root:
            self._root.after(0, self._root.destroy)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = self._root
        root.title("PTO — Review Tasks")
        root.configure(bg=BG)
        root.attributes("-topmost", True)
        root.resizable(True, True)

        # ── Header ────────────────────────────────────────────────────
        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 0))
        count = len(self._tasks)
        tk.Label(
            header,
            text=f"📋 Review {'Task' if count == 1 else f'{count} Tasks'}",
            bg=BG, fg=ACCENT, font=("Segoe UI", 12, "bold"),
        ).pack(side="left")
        tk.Button(
            header, text="✕", bg=BG, fg=MUTED, bd=0, cursor="hand2",
            font=("Segoe UI", 10), command=root.destroy,
        ).pack(side="right")

        tk.Frame(root, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(8, 0))

        # ── Task tabs (or single card) ─────────────────────────────────
        scroll_canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(root, orient="vertical", command=scroll_canvas.yview)
        scroll_canvas.configure(yscrollcommand=scrollbar.set)
        scroll_canvas.pack(side="left", fill="both", expand=True, padx=(16, 0), pady=8)
        scrollbar.pack(side="right", fill="y", pady=8)

        inner = tk.Frame(scroll_canvas, bg=BG)
        inner_id = scroll_canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(event):
            scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))
            scroll_canvas.itemconfig(inner_id, width=scroll_canvas.winfo_width())

        inner.bind("<Configure>", _on_configure)
        scroll_canvas.bind("<Configure>", _on_configure)

        for idx, task in enumerate(self._tasks):
            dups = self._duplicates.get(idx, [])
            vars_ = self._build_task_card(inner, idx, task, dups)
            self._vars.append(vars_)
            if idx < len(self._tasks) - 1:
                tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=10)

        # ── Footer buttons ────────────────────────────────────────────
        footer = tk.Frame(root, bg=BG)
        footer.pack(fill="x", padx=16, pady=(0, 14))
        self._status_lbl = tk.Label(footer, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9))
        self._status_lbl.pack(side="left")
        tk.Button(
            footer, text="Cancel", bg=SURFACE2, fg=FG, bd=0, padx=12, pady=4,
            cursor="hand2", font=("Segoe UI", 10), command=root.destroy,
        ).pack(side="right", padx=(8, 0))
        tk.Button(
            footer, text="Send to Destinations →",
            bg=ACCENT, fg=BG, bd=0, padx=14, pady=4,
            cursor="hand2", font=("Segoe UI", 10, "bold"),
            command=self._handle_confirm,
        ).pack(side="right")

        root.bind("<Escape>", lambda e: root.destroy())

    def _build_task_card(
        self, parent: tk.Frame, idx: int, task: Task, duplicates: list
    ) -> dict:
        """Build one task card and return its mutable variable dict."""
        card = tk.Frame(parent, bg=SURFACE, bd=0, pady=12, padx=12,
                        highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x", pady=(8, 0))

        vars_: dict = {}

        # ── Status badge ──────────────────────────────────────────────
        badge_frame = tk.Frame(card, bg=SURFACE)
        badge_frame.pack(fill="x")
        if task.needs_clarification:
            badge_text = "⚠ Needs Clarification"
            badge_color = YELLOW
        else:
            badge_text = "✓ Ready"
            badge_color = GREEN
        tk.Label(
            badge_frame, text=badge_text, bg=badge_color, fg=BG,
            font=("Segoe UI", 9, "bold"), padx=8, pady=2,
        ).pack(side="left")

        if idx > 0:
            tk.Label(
                badge_frame, text=f"  Task {idx + 1} of {len(self._tasks)}",
                bg=SURFACE, fg=MUTED, font=("Segoe UI", 9),
            ).pack(side="left", padx=(8, 0))

        # ── Duplicate warning ─────────────────────────────────────────
        if duplicates:
            dup_frame = tk.Frame(card, bg="#45475a", pady=4, padx=8)
            dup_frame.pack(fill="x", pady=(8, 0))
            tk.Label(
                dup_frame,
                text=f"⚠ {len(duplicates)} similar task(s) found in the last 24 h — check before submitting.",
                bg="#45475a", fg=YELLOW, font=("Segoe UI", 9),
            ).pack(side="left")

        # ── Clarification question ────────────────────────────────────
        if task.needs_clarification and task.clarification_query:
            cq_frame = tk.Frame(card, bg=SURFACE2, pady=6, padx=10)
            cq_frame.pack(fill="x", pady=(8, 0))
            tk.Label(
                cq_frame, text="🤔  " + task.clarification_query,
                bg=SURFACE2, fg=YELLOW, font=("Segoe UI", 9, "italic"),
                wraplength=500, justify="left",
            ).pack(anchor="w")

        # ── Title ─────────────────────────────────────────────────────
        self._field_label(card, "Title")
        title_var = tk.StringVar(value=task.title)
        vars_["title"] = title_var
        tk.Entry(
            card, textvariable=title_var, bg=SURFACE2, fg=FG,
            insertbackground=FG, font=("Segoe UI", 10), bd=0, relief="flat",
        ).pack(fill="x", pady=(2, 8), ipady=5)

        # ── Description ───────────────────────────────────────────────
        self._field_label(card, "Description")
        desc_text = tk.Text(
            card, bg=SURFACE2, fg=FG, insertbackground=FG,
            font=("Segoe UI", 10), wrap="word", bd=0, height=4, padx=6, pady=4,
        )
        desc_text.insert("1.0", task.description)
        desc_text.pack(fill="x", pady=(2, 8))
        vars_["description_widget"] = desc_text

        # ── Destination + Priority row ────────────────────────────────
        row = tk.Frame(card, bg=SURFACE)
        row.pack(fill="x", pady=(0, 8))

        # Destination toggle
        dest_frame = tk.Frame(row, bg=SURFACE)
        dest_frame.pack(side="left", fill="x", expand=True)
        self._field_label(dest_frame, "Destination")
        dest_var = tk.StringVar(value=task.destination.value)
        vars_["destination"] = dest_var
        dest_btn_frame = tk.Frame(dest_frame, bg=SURFACE)
        dest_btn_frame.pack(anchor="w")
        for dest in Destination:
            color = DEST_COLORS[dest]
            rb = tk.Radiobutton(
                dest_btn_frame, text=dest.value, variable=dest_var, value=dest.value,
                bg=SURFACE, fg=color, selectcolor=SURFACE2,
                activebackground=SURFACE, activeforeground=color,
                font=("Segoe UI", 9), indicatoron=True,
            )
            rb.pack(side="left", padx=(0, 10))

        # Priority selector
        pri_frame = tk.Frame(row, bg=SURFACE)
        pri_frame.pack(side="right", padx=(16, 0))
        self._field_label(pri_frame, "Priority")
        pri_var = tk.StringVar(value=task.priority.value)
        vars_["priority"] = pri_var
        pri_menu = ttk.Combobox(
            pri_frame, textvariable=pri_var,
            values=[p.value for p in Priority],
            state="readonly", width=10,
        )
        pri_menu.pack(anchor="w")

        # ── Due date ──────────────────────────────────────────────────
        self._field_label(card, "Due Date (YYYY-MM-DD, leave blank if none)")
        due_var = tk.StringVar(value=task.due_date or "")
        vars_["due_date"] = due_var
        due_entry = tk.Entry(
            card, textvariable=due_var, bg=SURFACE2, fg=FG,
            insertbackground=FG, font=("Segoe UI", 10), bd=0, width=16,
        )
        due_entry.pack(anchor="w", pady=(2, 4), ipady=4)

        # ── Include checkbox ──────────────────────────────────────────
        include_var = tk.BooleanVar(value=True)
        vars_["include"] = include_var
        tk.Checkbutton(
            card, text="Include this task", variable=include_var,
            bg=SURFACE, fg=FG, selectcolor=SURFACE2,
            activebackground=SURFACE, activeforeground=FG,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(4, 0))

        return vars_

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _field_label(parent, text: str) -> None:
        tk.Label(
            parent, text=text, bg=parent.cget("bg"), fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(anchor="w")

    def _center_window(self) -> None:
        root = self._root
        root.update_idletasks()
        h = min(self.BASE_HEIGHT + (len(self._tasks) - 1) * 100, 780)
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        x = (sw - self.WIDTH) // 2
        y = max((sh - h) // 2, 50)
        root.geometry(f"{self.WIDTH}x{h}+{x}+{y}")

    # ------------------------------------------------------------------
    # Confirm handler
    # ------------------------------------------------------------------

    def _handle_confirm(self) -> None:
        approved: list[Task] = []
        for idx, (task, vars_) in enumerate(zip(self._tasks, self._vars)):
            if not vars_["include"].get():
                continue
            try:
                dest = Destination(vars_["destination"].get())
            except ValueError:
                dest = Destination.UNCERTAIN
            try:
                priority = Priority(vars_["priority"].get())
            except ValueError:
                priority = Priority.MEDIUM

            due_raw = vars_["due_date"].get().strip()
            due = due_raw if due_raw else None

            desc_widget = vars_["description_widget"]
            desc = desc_widget.get("1.0", "end-1c").strip()

            approved.append(
                Task(
                    id=task.id,
                    title=vars_["title"].get().strip() or task.title,
                    description=desc or task.description,
                    destination=dest,
                    due_date=due,
                    priority=priority,
                    needs_clarification=task.needs_clarification,
                    clarification_query=task.clarification_query,
                    raw_input=task.raw_input,
                    status=task.status,
                )
            )

        if not approved:
            self._status_lbl.config(text="No tasks selected.", fg=RED)
            return

        self.close()
        threading.Thread(
            target=self._on_confirm, args=(approved,), daemon=True
        ).start()
