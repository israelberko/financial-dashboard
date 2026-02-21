"""
MCP (Model Context Protocol) server — Jira Context Provider.

Exposes Jira project structures, issue types, and metadata to the LLM at
inference time so routing decisions are grounded in real project data.

The server implements the MCP JSON-RPC transport over stdio and exposes
three tools:

  list_projects      → Returns all accessible Jira project keys + names.
  get_issue_types    → Returns issue types for a given project key.
  search_issues      → Performs a JQL search and returns a brief summary.

Run standalone:
    python -m pto.mcp.jira_mcp

Or wire it into an MCP host (e.g. Claude Desktop / mcp CLI):
    {
      "command": "python",
      "args": ["-m", "pto.mcp.jira_mcp"],
      "env": { ... }
    }
"""

import json
import logging
import sys
from typing import Any

from pto.integrations.jira_client import JiraClient
from pto.config import load_config

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# MCP protocol helpers (minimal stdio JSON-RPC 2.0 implementation)
# ---------------------------------------------------------------------------

def _send(obj: dict) -> None:
    """Write a JSON-RPC message to stdout followed by a newline."""
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def _error_response(req_id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _ok_response(req_id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

def _tool_list_projects(client: JiraClient, _params: dict) -> Any:
    projects = client.get_projects()
    return {
        "projects": [
            {"key": p["key"], "name": p["name"]} for p in projects
        ]
    }


def _tool_get_issue_types(client: JiraClient, params: dict) -> Any:
    project_key = params.get("project_key", "")
    if not project_key:
        raise ValueError("project_key is required")
    url = client._url(f"/rest/api/3/project/{project_key}")
    resp = client._session.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    issue_types = data.get("issueTypes", [])
    return {
        "project": project_key,
        "issue_types": [{"id": t["id"], "name": t["name"]} for t in issue_types],
    }


def _tool_search_issues(client: JiraClient, params: dict) -> Any:
    jql = params.get("jql", "")
    max_results = min(params.get("max_results", 10), 50)
    if not jql:
        raise ValueError("jql is required")
    url = client._url("/rest/api/3/search")
    resp = client._session.get(
        url,
        params={"jql": jql, "fields": "summary,status,assignee,priority", "maxResults": max_results},
        timeout=15,
    )
    resp.raise_for_status()
    issues = resp.json().get("issues", [])
    return {
        "total": resp.json().get("total", 0),
        "issues": [
            {
                "key": i["key"],
                "summary": i["fields"].get("summary", ""),
                "status": i["fields"].get("status", {}).get("name", ""),
                "assignee": (i["fields"].get("assignee") or {}).get("displayName", "Unassigned"),
                "priority": i["fields"].get("priority", {}).get("name", ""),
            }
            for i in issues
        ],
    }


# ---------------------------------------------------------------------------
# MCP tool registry
# ---------------------------------------------------------------------------

TOOLS_MANIFEST = [
    {
        "name": "list_projects",
        "description": "List all accessible Jira projects (key and name).",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_issue_types",
        "description": "Return issue types available for a specific Jira project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_key": {
                    "type": "string",
                    "description": "The Jira project key, e.g. 'ENG'.",
                }
            },
            "required": ["project_key"],
        },
    },
    {
        "name": "search_issues",
        "description": (
            "Execute a JQL query and return a brief summary of matching issues. "
            "Useful for duplicate detection and context gathering."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "jql": {
                    "type": "string",
                    "description": "A valid JQL query string.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (max 50).",
                    "default": 10,
                },
            },
            "required": ["jql"],
        },
    },
]

TOOL_HANDLERS = {
    "list_projects": _tool_list_projects,
    "get_issue_types": _tool_get_issue_types,
    "search_issues": _tool_search_issues,
}


# ---------------------------------------------------------------------------
# Main server loop
# ---------------------------------------------------------------------------

def run_server() -> None:
    """Read JSON-RPC messages from stdin and respond on stdout."""
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    cfg = load_config()
    jira_cfg = cfg.get("jira", {})

    try:
        client = JiraClient(
            base_url=jira_cfg["base_url"],
            email=jira_cfg["email"],
            api_token=jira_cfg["api_token"],
            default_project=jira_cfg.get("default_project", ""),
        )
    except KeyError as exc:
        logger.error("Jira config missing key: %s", exc)
        sys.exit(1)

    for raw_line in sys.stdin:
        raw_line = raw_line.strip()
        if not raw_line:
            continue

        try:
            request = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            _send(_error_response(None, -32700, f"Parse error: {exc}"))
            continue

        req_id = request.get("id")
        method = request.get("method", "")
        params = request.get("params", {})

        # --- MCP lifecycle methods ---
        if method == "initialize":
            _send(
                _ok_response(
                    req_id,
                    {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "pto-jira-mcp", "version": "1.0.0"},
                    },
                )
            )

        elif method == "tools/list":
            _send(_ok_response(req_id, {"tools": TOOLS_MANIFEST}))

        elif method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments", {})
            handler = TOOL_HANDLERS.get(tool_name)
            if handler is None:
                _send(_error_response(req_id, -32601, f"Unknown tool: {tool_name}"))
                continue
            try:
                result = handler(client, tool_args)
                _send(
                    _ok_response(
                        req_id,
                        {
                            "content": [
                                {"type": "text", "text": json.dumps(result, indent=2)}
                            ]
                        },
                    )
                )
            except Exception as exc:  # noqa: BLE001
                _send(_error_response(req_id, -32603, str(exc)))

        elif method == "notifications/initialized":
            pass  # No response needed for notifications

        else:
            _send(_error_response(req_id, -32601, f"Method not found: {method}"))


if __name__ == "__main__":
    run_server()
