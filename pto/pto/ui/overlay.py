"""
Lightweight "Always on Top" overlay window.

Shown immediately after Win+X fires, while the LLM processes the captured
text in the background.  Transitions to the SmartForm once results are ready.
"""

import logging
import threading
import tkinter as tk
from tkinter import ttk
from typing import Callable

logger = logging.getLogger(__name__)

# ── colour palette ──────────────────────────────────────────────────────────
BG = "#1e1e2e"
FG = "#cdd6f4"
ACCENT = "#89b4fa"
MUTED = "#6c7086"
ENTRY_BG = "#313244"
BORDER = "#45475a"


class OverlayWindow:
    """
    A small, always-on-top floating window with:
      - A multi-line text area pre-populated with captured text (editable).
      - A spinner/label while waiting for the LLM.
      - A "Submit" button that fires the processing pipeline.

    :param on_submit:  Called with (raw_text: str) when the user hits Submit.
    :param initial_text: Pre-filled from virtual copy; empty string = blank.
    """

    WIDTH = 520
    HEIGHT = 220

    def __init__(self, on_submit: Callable[[str], None], initial_text: str = ""):
        self._on_submit = on_submit
        self._initial_text = initial_text
        self._root: tk.Tk | None = None

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def show(self) -> None:
        """Build and run the overlay (blocking until closed)."""
        self._root = tk.Tk()
        self._build_ui()
        self._center_window()
        self._root.mainloop()

    def show_threaded(self) -> threading.Thread:
        """Open the overlay in its own daemon thread (non-blocking)."""
        t = threading.Thread(target=self.show, daemon=True)
        t.start()
        return t

    def close(self) -> None:
        if self._root:
            self._root.after(0, self._root.destroy)

    def set_loading(self, loading: bool) -> None:
        """Toggle loading state — called from the background thread."""
        if self._root:
            self._root.after(0, lambda: self._apply_loading(loading))

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = self._root
        root.title("PTO — Capture")
        root.configure(bg=BG)
        root.attributes("-topmost", True)
        root.resizable(False, False)
        root.overrideredirect(False)  # Keep title bar for drag-ability

        # ── Header ────────────────────────────────────────────────────
        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 0))
        tk.Label(
            header, text="⚡ PTO — New Task", bg=BG, fg=ACCENT,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")
        tk.Button(
            header, text="✕", bg=BG, fg=MUTED, bd=0, cursor="hand2",
            font=("Segoe UI", 10), command=root.destroy,
        ).pack(side="right")

        # ── Separator ─────────────────────────────────────────────────
        tk.Frame(root, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(8, 0))

        # ── Text area ─────────────────────────────────────────────────
        text_frame = tk.Frame(root, bg=ENTRY_BG, highlightbackground=BORDER,
                              highlightthickness=1)
        text_frame.pack(fill="both", expand=True, padx=16, pady=10)

        self._text = tk.Text(
            text_frame, bg=ENTRY_BG, fg=FG, insertbackground=FG,
            font=("Segoe UI", 10), wrap="word", bd=0, padx=8, pady=8,
            height=5,
        )
        self._text.pack(fill="both", expand=True)
        if self._initial_text:
            self._text.insert("1.0", self._initial_text)
        self._text.focus_set()

        # ── Footer ────────────────────────────────────────────────────
        footer = tk.Frame(root, bg=BG)
        footer.pack(fill="x", padx=16, pady=(0, 14))

        self._status_label = tk.Label(
            footer, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9)
        )
        self._status_label.pack(side="left")

        self._submit_btn = tk.Button(
            footer,
            text="Analyse →",
            bg=ACCENT, fg=BG,
            font=("Segoe UI", 10, "bold"),
            bd=0, padx=14, pady=4, cursor="hand2",
            command=self._handle_submit,
        )
        self._submit_btn.pack(side="right")

        # Bind Enter (without Shift) to submit
        root.bind("<Return>", lambda e: self._handle_submit() if not (e.state & 1) else None)
        root.bind("<Escape>", lambda e: root.destroy())

    def _center_window(self) -> None:
        root = self._root
        root.update_idletasks()
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        x = (sw - self.WIDTH) // 2
        y = int(sh * 0.35)
        root.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")

    def _handle_submit(self) -> None:
        raw = self._text.get("1.0", "end-1c").strip()
        if not raw:
            self._status_label.config(text="Please enter some text first.", fg="#f38ba8")
            return
        self._apply_loading(True)
        threading.Thread(target=self._run_callback, args=(raw,), daemon=True).start()

    def _run_callback(self, raw: str) -> None:
        try:
            self._on_submit(raw)
        except Exception:  # noqa: BLE001
            logger.exception("Error in overlay submit callback")
        finally:
            self.close()

    def _apply_loading(self, loading: bool) -> None:
        if loading:
            self._submit_btn.config(state="disabled", text="Analysing…")
            self._status_label.config(text="Sending to LLM…", fg=MUTED)
        else:
            self._submit_btn.config(state="normal", text="Analyse →")
            self._status_label.config(text="")
