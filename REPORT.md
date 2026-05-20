# MCP + ADK POC — Report


## 1. What is MCP and why does it exist?

MCP (Model Context Protocol) is a protocol that lets an AI client 
like Claude Code talk to external tools and data. Before MCP every
tool integration was a one-off: this client knows how to call this 
API, that client doesn't. MCP standardises the handshake — a server
advertises tools, resources, and prompts; the client lists them and
calls them. In the Personal Notes server, I built three tools and one 
resource with a SQLite storage, using stdio as the transport method. 
The same server now works in any MCP-aware client without changes.

## 2. What is ADK, and how is its agent loop different from `while True`?

ADK is Google's framework for building AI agents — the LLM plus its
tools, instructions, sessions, and memory. The naive version is
`while True: response = llm(prompt + history); maybe_call_tools(...)`.
ADK's loop adds the structure that makes that production-shaped: the
**Runner** drives the iteration, **Session** is the durable transcript
of one conversation (events, not just messages), **Memory** is the
searchable cross-session knowledge, **callbacks** hook lifecycle points
(before/after agent, before/after model, before/after tool), and tools
are validated function declarations, not regex over text. You stop
writing glue — retries, tool-call parsing, state persistence — and
write an Agent declaration plus a few callbacks.

## 3. What surprised me

**MCP**
- Tool descriptions are prompts, not docs. With a vague instruction the
  model still picks the right tool because the tool docstring sells it.
- The server is trivial — FastMCP is essentially decorators. The hard
  part is the Claude Code wiring (`claude mcp add ...`), not the code.
- Resources vs tools is a real distinction: tools are actions with side
  effects, resources are read-only context the model can pull in.

**ADK**
- Memory is *generated from sessions*, not the raw chat log. You must
  explicitly call `add_session_to_memory(session)` or the next session
  knows nothing — and that catches a lot of people.
- `InMemoryMemoryService` is process-local, so even with persistent
  SQLite sessions, memory dies on restart unless you re-seed it from
  past sessions. We do that in a `before_agent_callback`.
- Gemini 2.5 Flash has reasoning on by default and can return
  `finish_reason=STOP` with empty content. Set `thinking_budget=0` in
  `generate_content_config` for chat-style agents.

## 4. What I'd build next given a week

- A real personal-OS agent: wire the MCP notes server to the ADK agent
  so the agent can `add_note` for me ambiently as I talk to it, and
  `search_notes` when I ask. Two halves of this POC become one tool.
- Replace `InMemoryMemoryService` with a small Postgres-backed memory
  store + embedding search, so recall isn't keyword-only and survives
  restart without re-seeding from sessions on boot.
- Deploy the ADK agent to Cloud Run with `adk deploy` and use it from my phone as a daily
  standup logger that pings me at 9am.

---

**Two-minute elevator answer:**
*MCP exists so any AI client can use any tool without a custom integration
— it's USB for LLMs. I'd pick ADK over `while True` because it makes the
parts a serious agent needs (session persistence, cross-conversation
memory, lifecycle hooks, validated tool calls) free, so I can write the
agent's behaviour and not focusing completely on the Logic to set up the whole architecture.*
