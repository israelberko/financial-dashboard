#!/usr/bin/env python3
"""
Personal Task Orchestrator (PTO) — entry point.

Usage:
    python main.py               # Start full app (dashboard + hotkey listener)
    python main.py --dashboard   # Dashboard only (no hotkey registration)
    python main.py --mcp         # Run the Jira MCP server (stdio transport)
    python main.py --sync        # Flush the offline queue and exit
    python main.py --version     # Print version and exit
"""

import argparse
import logging
import sys

from pto import __version__
from pto.storage import init_db


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
        datefmt="%H:%M:%S",
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="pto",
        description="Personal Task Orchestrator — capture, classify, and dispatch tasks.",
    )
    parser.add_argument("--version", action="store_true", help="Print version and exit")
    parser.add_argument("--dashboard", action="store_true", help="Open dashboard only")
    parser.add_argument("--mcp", action="store_true", help="Run Jira MCP server (stdio)")
    parser.add_argument("--sync", action="store_true", help="Sync offline queue and exit")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    _setup_logging(args.verbose)
    logger = logging.getLogger("pto.main")

    if args.version:
        print(f"PTO v{__version__}")
        sys.exit(0)

    if args.mcp:
        from pto.mcp.jira_mcp import run_server
        run_server()
        return

    init_db()

    if args.sync:
        from pto.orchestrator import Orchestrator
        orch = Orchestrator()
        orch._init_integrations()
        orch._sync_pending()
        logger.info("Sync complete.")
        return

    if args.dashboard:
        from pto.storage import get_all_tasks
        from pto.ui.dashboard import DashboardWindow

        dash = DashboardWindow(refresh_interval=30)
        dash.show()
        return

    # Default: full app
    from pto.orchestrator import Orchestrator
    logger.info("Starting PTO v%s", __version__)
    orch = Orchestrator()
    orch.run()


if __name__ == "__main__":
    main()
