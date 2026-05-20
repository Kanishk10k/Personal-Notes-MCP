# Personal Notes MCP Server

A tiny [Model Context Protocol](https://modelcontextprotocol.io) server that
gives Claude Code a personal-notes scratchpad. Built with `FastMCP`,
backed by a local SQLite file, served over stdio.

This is half of a learn-MCP+ADK POC — the ADK half lives in `../adk-agent`.

## Tools and resource

| Kind     | Name                  | What it does                                                |
|----------|-----------------------|-------------------------------------------------------------|
| tool     | `add_note`            | Save a note (`title`, `body`, optional `tags: list[str]`)   |
| tool     | `search_notes`        | Substring match across title/body/tags; `""` returns all    |
| tool     | `delete_note`         | Delete by `id`                                              |
| resource | `notes://all`         | Every note as a JSON array (newest first)                   |

Storage: `notes.db` (SQLite) created next to `main.py` on first call.
Schema is `(id, title, body, tags, created_at)` with `tags` stored as
comma-separated strings and surfaced to clients as `list[str]`.

## Prereqs

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) on PATH (`uv --version`)
- [Claude Code](https://claude.com/claude-code) CLI on PATH (`claude --version`)
- Node + npx (only needed for the optional MCP Inspector)

## Install

```powershell
cd C:\path\to\mcp-server
uv sync
```

`uv sync` reads `pyproject.toml` + `uv.lock` and materializes `.venv` with
the pinned `mcp[cli]` install.

## Wire into Claude Code

```powershell
claude mcp add personal-notes -- `
  uv --directory C:\path\to\mcp-server run main.py
```

Verify:

```powershell
claude mcp list
# personal-notes: ... - ✓ Connected
```

Inside a Claude Code session, `/mcp` should list `personal-notes` with three
tools (`add_note`, `search_notes`, `delete_note`) and one resource
(`notes://all`).

To remove later: `claude mcp remove personal-notes`.

## Try it

In Claude Code, prompts like the following should all route correctly:

1. *"save a note about today's standup: worked on the login redesign"* → `add_note`
2. *"what did I write down about login?"* → `search_notes`
3. *"show me everything I've saved"* → `search_notes("")` or the `notes://all` resource
4. *"drop note 1"* → `delete_note`
5. *"hey, can you save this somewhere? bug in the auth flow when SSO times out"* → `add_note`

## Debug with the MCP Inspector

```powershell
npx @modelcontextprotocol/inspector `
  uv --directory C:\path\to\mcp-server run main.py
```

Opens a web UI where you can call each tool / read the resource without
restarting Claude Code.

## Run standalone (for piping JSON-RPC manually)

```powershell
uv run main.py
```

Reads stdio. Useful only with an MCP client attached.
