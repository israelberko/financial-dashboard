"""
Global hotkey listener and virtual-copy mechanism.

On Win + X:
  1. Simulate Ctrl+C to copy the currently selected text.
  2. Read the clipboard.
  3. Fire the registered callback with the captured text (or "" if nothing
     was selected).

Uses `keyboard` for global hotkey registration (works on Linux/Windows/macOS)
and `pyperclip` for cross-platform clipboard access.
"""

import logging
import subprocess
import sys
import time
from typing import Callable

import keyboard
import pyperclip

logger = logging.getLogger(__name__)

# The hotkey combination as recognised by the `keyboard` library.
HOTKEY = "win+x"

# How long to wait (seconds) for the clipboard to be populated after
# simulating Ctrl+C before reading it.
CLIPBOARD_SETTLE_DELAY = 0.15


class HotkeyListener:
    """
    Registers the global Win+X hotkey and calls *callback* with the
    captured text whenever it fires.

    Usage::

        listener = HotkeyListener(callback=on_capture)
        listener.start()        # non-blocking
        ...
        listener.stop()
    """

    def __init__(self, callback: Callable[[str], None]):
        self._callback = callback
        self._hook = None

    def start(self) -> None:
        logger.info("Registering global hotkey: %s", HOTKEY)
        self._hook = keyboard.add_hotkey(HOTKEY, self._on_hotkey, suppress=True)

    def stop(self) -> None:
        if self._hook is not None:
            keyboard.remove_hotkey(self._hook)
            self._hook = None
            logger.info("Hotkey listener stopped")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _on_hotkey(self) -> None:
        text = self._virtual_copy()
        logger.debug("Hotkey fired; captured %d chars", len(text))
        try:
            self._callback(text)
        except Exception:  # noqa: BLE001
            logger.exception("Error in hotkey callback")

    @staticmethod
    def _virtual_copy() -> str:
        """
        Simulate Ctrl+C to copy selected text, then return the clipboard
        contents.  Returns "" if nothing was selected or clipboard is empty.
        """
        # Save current clipboard so we can detect whether Ctrl+C produced
        # new content.
        try:
            previous = pyperclip.paste()
        except Exception:
            previous = ""

        # Simulate copy keystroke
        keyboard.send("ctrl+c")
        time.sleep(CLIPBOARD_SETTLE_DELAY)

        try:
            captured = pyperclip.paste()
        except Exception:
            captured = ""

        # If clipboard didn't change, nothing was selected.
        if captured == previous:
            return ""
        return captured
