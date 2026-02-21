# Personal Task Orchestrator (PTO)

A smart, local ingestion layer that transforms unstructured text from any source (Teams, Outlook, Browser) into well-defined tasks in **Jira** (Work) or **Google Tasks** (Personal) with minimal friction, powered by **Amazon Bedrock** (Claude 3 / Llama 3).

---

## Features

| Feature | Details |
|---|---|
| **Global Hotkey** | `Win + X` captures selected text via virtual copy |
| **LLM Processing** | Amazon Bedrock — Claude 3 Sonnet (default) |
| **Smart Form** | Pre-filled, editable review dialog before submission |
| **Task Splitting** | Multiple action items → multiple task cards |
| **Auto-Routing** | Work context → Jira · Personal context → Google Tasks |
| **Clarification Loop** | LLM flags missing info and generates specific questions |
| **Duplicate Detection** | Checks local DB and Jira/Google for similar recent tasks |
| **Unified Dashboard** | Timeline view with deep links to native apps |
| **Offline Mode** | SQLite cache; auto-syncs when connectivity returns |
| **MCP Server** | Jira context server (project structures + metadata) |

---

## Quick Start

### 1. Prerequisites

- Python 3.11+
- `tkinter` (usually included; on Debian/Ubuntu: `sudo apt install python3-tk`)
- AWS credentials with Amazon Bedrock access (Claude 3 or Llama 3)
- Jira API token (optional)
- Google Cloud OAuth credentials (optional)

### 2. Install

```bash
cd pto/
pip install -r requirements.txt
# or: pip install -e .
```

### 3. Configure

```bash
cp config.yaml.example ~/.pto/config.yaml
# Edit ~/.pto/config.yaml — fill in your Bedrock region, Jira token, etc.
```

For Google Tasks:
1. Create a project in [Google Cloud Console](https://console.cloud.google.com/).
2. Enable the **Google Tasks API**.
3. Create an **OAuth 2.0 Desktop App** credential.
4. Download `credentials.json` → save to `~/.pto/google_credentials.json`.

### 4. Run

```bash
# Full app (dashboard + global hotkey)
python main.py

# Dashboard only (no hotkey)
python main.py --dashboard

# Flush offline queue and exit
python main.py --sync

# Jira MCP server (stdio transport — for use with MCP clients)
python main.py --mcp

# Verbose logging
python main.py -v
```

---

## Project Structure

```
pto/
├── main.py                  Entry point & CLI
├── config.yaml.example      Template — copy to ~/.pto/config.yaml
├── requirements.txt
├── setup.py
└── pto/
    ├── __init__.py
    ├── models.py            Data models (Task, LLMResponse, enums)
    ├── config.py            YAML config loader
    ├── hotkey.py            Global Win+X listener + virtual copy
    ├── orchestrator.py      Core pipeline coordinator
    ├── llm/
    │   ├── bedrock.py       Amazon Bedrock client (Converse API)
    │   └── prompts.py       System prompt + user message builder
    ├── integrations/
    │   ├── jira_client.py   Jira REST API v3
    │   └── google_tasks.py  Google Tasks API v1 (OAuth 2.0)
    ├── mcp/
    │   └── jira_mcp.py      MCP server — Jira context provider (stdio JSON-RPC)
    ├── storage/
    │   └── db.py            SQLite cache (offline support + sync state)
    └── ui/
        ├── overlay.py       Win+X capture overlay
        ├── smart_form.py    Pre-filled review dialog
        └── dashboard.py     Unified task dashboard
```

---

## Architecture

```
Win+X
  │
  ▼
OverlayWindow  ──── user edits / confirms ────►
                                               LLM (Bedrock)
                                                 │  (+ Jira MCP context)
                                               SmartFormWindow
                                                 │  (user review)
                                               Orchestrator
                                               ├── SQLite (save)
                                               ├── JiraClient    → Jira issue
                                               └── GoogleTasks   → Google task
                                                        │
                                               Dashboard (live refresh)
```

---

## Task JSON Schema

The LLM always returns this structure:

```json
{
  "tasks": [
    {
      "title": "Fix login redirect bug",
      "description": "Users are redirected to /home instead of /dashboard after login.",
      "destination": "Jira",
      "due_date": "2024-07-15",
      "priority": "High",
      "needs_clarification": false,
      "clarification_query": ""
    }
  ]
}
```

---

## MCP Server (Jira Context)

The bundled MCP server exposes three tools to any MCP-compatible client:

| Tool | Description |
|---|---|
| `list_projects` | Returns all accessible Jira project keys + names |
| `get_issue_types` | Returns issue types for a given project key |
| `search_issues` | Executes a JQL query and returns a brief summary |

**Wire it into an MCP host** (e.g. Claude Desktop `mcp_servers` config):

```json
{
  "pto-jira": {
    "command": "python",
    "args": ["-m", "pto.mcp.jira_mcp"],
    "cwd": "/path/to/pto"
  }
}
```

---

## Edge Cases

| Scenario | Behaviour |
|---|---|
| Vague input ("Do it") | `needs_clarification: true` + specific question shown in form |
| Offline / Bedrock down | Placeholder task created; LLM retry on next launch |
| Network failure on push | Task saved as `pending`; retried on next sync or `--sync` |
| Duplicate task | Warning banner shown in SmartForm |
| Mixed work + personal | Multiple task cards; each routed independently |
| Uncertain destination | Saved locally; user re-routes from dashboard |

---

## AWS Credentials

PTO uses `boto3`'s standard credential chain — no secrets in code or config:

1. Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
2. `~/.aws/credentials`
3. IAM instance profile (EC2/ECS)

Ensure your IAM user/role has `bedrock:InvokeModel` permission on the chosen model ARN.
