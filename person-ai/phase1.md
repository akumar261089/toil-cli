# Phase 1: Foundation Core — Detailed Implementation Plan

> **Cognitive AI OS** · Weeks 1–3 · 6 Features · 28 Tasks · 15 Acceptance Tests

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Build Order](#2-build-order)
3. [Repository Structure](#3-repository-structure)
4. [Week-by-Week Plan](#4-week-by-week-plan)
   - [Week 0 — Pre-phase setup](#week-0--pre-phase-setup)
   - [Week 1 — Secrets, safety, memory](#week-1--secrets-safety-memory)
   - [Week 2 — Model router + tool executor](#week-2--model-router--tool-executor)
   - [Week 3 — API gateway + integration + MVP demo](#week-3--api-gateway--integration--mvp-demo)
5. [Feature Specifications](#5-feature-specifications)
   - [F1.1 Multi-model router](#f11-multi-model-router)
   - [F1.2 Tool executor engine](#f12-tool-executor-engine)
   - [F1.3 Memory stack — tier 1 & 2](#f13-memory-stack--tier-1--2)
   - [F1.4 Harm classifier — runtime safety gate](#f14-harm-classifier--runtime-safety-gate)
   - [F1.5 API gateway + session management](#f15-api-gateway--session-management)
   - [F1.6 Secrets vault integration](#f16-secrets-vault-integration)
6. [Technology Stack](#6-technology-stack)
7. [MVP Demo](#7-mvp-demo)
8. [Risk Register](#8-risk-register)
9. [Definition of Done](#9-definition-of-done)

---

## 1. Executive Summary

Phase 1 builds the **irreducible minimum** of the Cognitive AI OS: a safe, cost-controlled runtime that can receive tasks, dispatch them to the correct language model, execute tools with permission gating, persist memory across calls, and enforce a safety gate before every action.

Every subsequent phase (2–6) assumes these six primitives exist and are reliable.

**At the end of Week 3, the system can:**

- Take a natural language goal via HTTP
- Reason over it with a selected model
- Use bash / file / web tools to gather information
- Store results in two-tier memory
- Stream results back to the caller in real time
- Block dangerous actions via safety gate
- Inject secrets from vault at runtime — never from source code

**Phase 1 outputs a working AI tool runtime — think of it as:**

```
LangChain + tool execution + memory + safety gate
```

---

## 2. Build Order

Build in this exact sequence. Each module is a dependency of the one after it.

```
1. Secrets vault        ← every other module reads credentials through this
       ↓
2. Harm classifier      ← tool executor depends on this for safety checks
       ↓
3. Memory stack         ← model router uses memory for cost ledger
       ↓
4. Model router         ← tool executor calls the model for reasoning
       ↓
5. Tool executor        ← wraps tools with routing, permission gating, safety
       ↓
6. API gateway          ← public surface area, ties everything together
```

---

## 3. Repository Structure

```
ai_os/
├── core/
│   ├── model_router.py          # ModelAdapter ABC, routing table
│   ├── model_adapters.py        # Anthropic, OpenAI, Ollama adapters
│   ├── fallback_manager.py
│   └── cost_ledger.py
├── tools/
│   ├── base.py                  # Tool ABC + ToolRegistry
│   ├── bash_tool.py
│   ├── file_tool.py
│   ├── web_search_tool.py
│   ├── http_tool.py
│   ├── executor.py              # ToolExecutor + PermissionManager
│   └── permission.py
├── memory/
│   ├── client.py                # MemoryClient interface
│   ├── working.py               # Redis backend (Tier 1)
│   ├── session.py               # Postgres backend (Tier 2)
│   └── router.py                # Tier selection logic
├── safety/
│   ├── harm_classifier.py
│   ├── rule_engine.py
│   └── approval_gate.py
├── api/
│   ├── main.py                  # FastAPI app
│   ├── auth.py                  # JWT middleware
│   ├── session.py               # SessionManager
│   └── streaming.py             # SSE StreamRouter
├── secrets/
│   ├── client.py                # SecretsClient ABC
│   ├── vault_backend.py
│   └── cache.py
├── tests/
│   ├── test_model_router.py
│   ├── test_tool_executor.py
│   ├── test_memory.py
│   └── test_safety.py
├── prompts/
│   ├── system.yaml
│   └── tool_use.yaml
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

---

## 4. Week-by-Week Plan

### Week 0 — Pre-phase setup

> 2–3 days. **Do not skip this.** Stable foundations prevent rework in weeks 1–3.

| Task                       | Description                                                                                 |
| -------------------------- | ------------------------------------------------------------------------------------------- |
| Git repo + branch strategy | `main` (production), `develop` (integration), `feature/*` (work branches)                   |
| Docker Compose             | Postgres 16, Redis 7, HashiCorp Vault dev server, app container                             |
| DB schemas                 | Apply migrations: `sessions`, `session_memory`, `audit_log` tables                          |
| CI pipeline                | GitHub Actions: lint (ruff), type-check (mypy), pytest on every PR                          |
| pyproject.toml             | Pinned dependencies, pre-commit hooks (ruff + mypy)                                         |
| Prompt templates           | `prompts/system.yaml`, `prompts/tool_use.yaml` directory structure                          |
| pytest config              | `asyncio_mode=auto`, coverage threshold ≥ 80%, markers: `unit`, `integration`, `acceptance` |

---

### Week 1 — Secrets, safety, memory

> Days 1–5. Build the safety and data layers **before any model calls** touch the system.

#### Days 1–2: Secrets vault

1. Define `SecretsClient` ABC with `async get(name: str) → SecretValue`
2. Implement `VaultBackend`: `hvac.Client` + KV v2 engine + token renewal background task
3. Implement `EnvBackend`: reads `os.environ`, maps flat keys to namespaced paths (local dev only — never committed)
4. Implement `SecretCache`: `{name: (value, fetched_at)}` dict + 15-min TTL check
5. Add `LogSanitizer`: structlog processor that redacts strings matching secret patterns
6. Write unit tests: missing secret raises `SecretNotFoundError`; cache returns fresh value after TTL expiry

#### Day 3: Harm classifier

1. Define `ActionProposal` and `SafetyDecision` dataclasses (Pydantic v2)
2. Build `RuleEngine`: compile regex patterns from `rules.yaml` at startup
3. Build `HeuristicScorer`: additive risk scoring from reversibility + scope + data sensitivity
4. Build `HarmClassifier`: `RuleEngine` first → if score inconclusive (3–6) → run `HeuristicScorer`
5. Build `HumanApprovalGate`: `POST /approvals` creates `asyncio.Future`, blocks coroutine until resolved
6. Write unit tests: `rm -rf` scores 10; web search scores ≤ 3; approval gate round-trip passes

#### Days 4–5: Memory stack

1. Define `MemoryClient` interface: `async get(key)`, `set(key, val, ttl)`, `delete(key)`
2. Implement `WorkingMemory` wrapping `redis.asyncio` with TTL refresh on read
3. Implement `SessionMemory` wrapping `asyncpg` with upsert-on-conflict
4. Build `MemoryRouter`: route to tier based on `ttl` presence and value size
5. Add `GET /memory/debug?session_id=` endpoint for inspection (dev environment only)
6. Write unit + integration tests: P99 < 5ms under load; survives process restart

---

### Week 2 — Model router + tool executor

> Days 6–10. The core runtime: model dispatch and tool execution. By end of week 2 the system can call a model and execute a tool safely.

#### Day 6: Model adapters

1. Define `ModelAdapter` ABC: `generate(prompt, tools) → ModelResponse`, `count_tokens()`, `cost_per_1k()`
2. Implement `AnthropicAdapter` wrapping `anthropic.AsyncAnthropic`
3. Implement `OpenAIAdapter` wrapping `openai.AsyncOpenAI`
4. Implement `OllamaAdapter` wrapping local Ollama REST API (used for all test fixture isolation)

#### Day 7: Model router + fallback + cost ledger

1. Build `ModelRouter` with `route(task_type) → ModelAdapter` using `ROUTING_TABLE` dict
2. Implement `FallbackManager`: try primary → log → try secondary → try tertiary, max 3 retries with exponential backoff
3. Implement `CostLedger`: Redis hash `{session_id: cumulative_cost_usd}`, atomic `INCRBYFLOAT`
4. Raise `BudgetExceeded` before API call when session cost limit would be breached
5. Unit tests: routing table correct for all 5 `TaskType` values; fallback triggers on mock 429

#### Day 8: Tool ABC + built-in tools

1. Define `Tool` ABC: `name`, `description`, `input_schema` (JSON Schema), `required_scope`, `execute(args) → ToolResult`
2. Implement `BashTool`: async subprocess + stdout/stderr capture
3. Implement `FileTool`: read, write (atomic via temp file + rename), search (ripgrep), tree
4. Implement `WebSearchTool`: wrapping Tavily or SerpAPI
5. Implement `HttpTool`: wrapping `httpx.AsyncClient`

#### Days 9–10: ToolRegistry + PermissionManager + ToolExecutor

1. Build `ToolRegistry`: `register(tool)`, `get(name)`, `list_available(scope)`
2. Build `PermissionManager`: `check_scope(agent_id, tool_name) → bool`, raises `PermissionDenied`
3. Build `ToolExecutor`: pre-log → `harm_classifier.check()` → execute → post-log, wrapped in `asyncio.wait_for`
4. Integration test: task → `model_router` → `tool_executor` → memory round-trip

---

### Week 3 — API gateway + integration + MVP demo

> Days 11–15. Public surface area, end-to-end wiring, load testing, and the MVP demo.

#### Days 11–12: FastAPI gateway + session management

1. FastAPI app with lifespan: startup connects Redis + Postgres + loads model adapters
2. JWT middleware: `Depends(verify_token)` on all protected routes, extracts `user_id` into request context
3. `SessionManager`: `create_session(user_id)`, `get_session(id)`, `expire_session(id)`
4. `POST /task`: validate → create/get session → enqueue task → return `{task_id, session_id}`
5. `GET /stream/{task_id}`: `StreamingResponse` with `asyncio.Queue` per `task_id`, yield SSE events

#### Day 13: Rate limiting + health endpoint

1. Rate limiter via `slowapi`: `@limiter.limit("60/minute")` on all POST endpoints, 429 + `Retry-After` on breach
2. `GET /health`: ping Redis, Postgres, each model adapter → return `{memory: ok, models: ok, tools: ok, uptime}`
3. `GET /memory/debug` (dev only): all keys for `session_id`, gated behind dev environment flag

#### Days 14–15: Integration, load test, MVP demo

1. End-to-end test: `POST /task` → model call → tool → SSE stream → correct result
2. Safety gate integration test: `rm -rf /` blocked end-to-end, appropriate SSE error event emitted
3. Load test: 100 concurrent sessions, working memory P99 < 5ms
4. MVP demo: "analyze repo" task runs end-to-end, streams reasoning + tool calls + final summary
5. Zero-secret log check: grep of all test run logs contains no raw API keys

---

## 5. Feature Specifications

---

### F1.1 Multi-model router

> **Tag:** Core infra · **Week:** 2, Days 6–7

#### Purpose

Single unified interface that dispatches any task to the optimal LLM based on task type, cost envelope, and latency SLA. No upstream code ever references a specific model directly — the router is the only coupling point.

#### Inputs

```python
task_type: TaskType   # enum: CODING | REASONING | FAST | EMBEDDING | LOCAL
prompt: str
tools: list[ToolSpec] | None
max_cost_usd: float | None
session_id: str
```

#### Outputs

```python
ModelResponse {
    text: str
    model_used: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    latency_ms: int
}
```

#### Routing Table

```python
ROUTING_TABLE = {
    TaskType.CODING:     "deepseek-coder-v2",       # code quality, tool use
    TaskType.REASONING:  "claude-3-5-sonnet",        # complex multi-step reasoning
    TaskType.FAST:       "claude-3-5-haiku",         # simple tasks, low latency
    TaskType.EMBEDDING:  "text-embedding-3-small",   # vector memory
    TaskType.LOCAL:      "ollama/llama3.2",          # privacy, offline, test fixtures
}
```

#### Contracts & Invariants

- All models expose `generate(prompt, tools=None) → ModelResponse`
- Router falls back to next cheapest model on 429 / 5xx, max 3 retries with exponential backoff
- Cost tracking is atomic — every call updates per-session budget ledger before returning
- Model selection is a pure function: same inputs always return same model choice
- If `max_cost_usd` is set and session total would exceed it, raise `BudgetExceeded` before API call

#### Implementation Steps

1. Define `ModelAdapter` ABC with `generate()`, `count_tokens()`, `cost_per_1k()`
2. Implement `AnthropicAdapter` wrapping `anthropic.AsyncAnthropic`
3. Implement `OpenAIAdapter` wrapping `openai.AsyncOpenAI`
4. Implement `OllamaAdapter` wrapping local Ollama REST API
5. Build `ModelRouter` class with `route(task_type) → ModelAdapter`
6. Implement `FallbackManager`: try primary → log failure → try secondary adapter
7. Implement `CostLedger`: Redis hash `{session_id: cumulative_cost_usd}`

#### Acceptance Criteria

- [ ] Router selects correct model for all 5 `TaskType` values in unit tests
- [ ] Fallback triggers within 200ms on simulated 429 response from primary
- [ ] Cost ledger accurate to within 1% of actual API invoice across 100 test calls
- [ ] `BudgetExceeded` raised before API call when session limit reached

---

### F1.2 Tool executor engine

> **Tag:** Core infra · **Week:** 2, Days 8–10

#### Purpose

Sandboxed, permission-gated execution layer for all external tools. The executor is the **only code path allowed to perform side effects** — filesystem writes, network calls, subprocess execution. All tool calls flow through here.

#### Inputs

```python
ToolCall {
    name: str                      # tool name from registry
    args: dict                     # validated against tool's input_schema
    caller_agent_id: str
    permission_scope: list[str]
}
```

#### Outputs

```python
ToolResult {
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    artifacts: list[Path]
}
```

#### Built-in Tools (Phase 1)

```
BashTool        scope: BASH_EXEC           shell commands in /workspace
FileTool        scope: FILESYSTEM_READ     read / search / tree operations
                scope: FILESYSTEM_WRITE    write / create / delete files
WebSearchTool   scope: WEB_SEARCH          search engine queries
HttpTool        scope: HTTP_GET            outbound HTTP GET requests
                scope: HTTP_POST           outbound HTTP POST requests
```

#### Contracts & Invariants

- Every tool call is pre-logged (before execution) and post-logged (after execution)
- Pre-log includes: `tool_name`, `args_hash`, `caller_agent_id`, `permission_scope`
- Harm classifier is called between pre-log and execution — blocked if risk ≥ 8
- Timeout: 30s default, configurable per-tool up to 300s via tool metadata
- Return types are strictly typed — `ToolResult` fields are never raw string blobs
- `PermissionManager` raises `PermissionDenied` if agent scope doesn't include `required_scope`

#### Implementation Steps

1. Define `Tool` ABC: `name`, `description`, `input_schema` (JSON Schema), `required_scope`, `execute(args) → ToolResult`
2. Implement `BashTool` with async subprocess stdout/stderr capture
3. Implement `FileTool` with read, write (atomic), search (ripgrep), tree ops
4. Implement `WebSearchTool` wrapping Tavily or SerpAPI
5. Implement `HttpTool` wrapping `httpx.AsyncClient`
6. Build `ToolRegistry`: `register(tool)`, `get(name)`, `list_available(scope)`
7. Build `PermissionManager`: `check_scope(agent_id, tool_name) → bool`
8. Build `ToolExecutor`: pre-log → harm-check → execute → post-log in `asyncio.wait_for`

#### Acceptance Criteria

- [ ] `BashTool` without `FILESYSTEM_WRITE` scope cannot write outside `/workspace`
- [ ] Tool that hangs terminates within timeout + 500ms buffer and returns `exit_code=-1`
- [ ] All tool calls appear in execution log within 50ms of invocation (pre-log)
- [ ] `PermissionManager` blocks tool call when agent scope doesn't include required scope

---

### F1.3 Memory stack — tier 1 & 2

> **Tag:** Memory · **Week:** 1, Days 4–5

#### Purpose

Two-tier persistent memory. Working memory (Redis) gives sub-second volatile access for active task state. Session memory (Postgres) gives durable, queryable storage that survives process restarts. These are the minimum memory primitives for reliable agent operation.

#### Memory Architecture

```
Tier 1 — Working memory (Redis)
  TTL:     1 hour (refreshed on read)
  Max:     2MB per session
  Latency: < 5ms P99
  Use:     active scratchpad, last N turns context

Tier 2 — Session memory (Postgres JSONB)
  TTL:     none (explicit expiry only)
  Max:     unlimited
  Latency: < 20ms P99
  Use:     task results, user preferences, reasoning traces

Key convention:  {namespace}:{session_id}:{key}
  e.g.  scratch:sess_abc:last_output
        task:sess_abc:plan_goal_123
```

#### Inputs

```python
MemoryWrite {
    key: str          # format: namespace:session_id:key
    value: Any        # must be JSON-serializable
    ttl: int | None   # seconds; REQUIRED for Tier 1
    tier: Tier1 | Tier2 | Auto
}
```

#### Outputs

```python
MemoryRead {
    value: Any
    hit: bool
    source_tier: Tier
    age_seconds: int
}
```

#### Contracts & Invariants

- Reads check Working memory first (cache-aside) — Tier 1 miss promotes from Tier 2
- Writes to Tier 1 without TTL raise `MissingTTLError` — no silent unbounded keys
- Session memory uses upsert-on-conflict — idempotent writes
- Memory namespaces are session-scoped — cross-session reads raise `MemoryIsolationError`

#### Database Schema

```sql
CREATE TABLE session_memory (
    session_id  UUID        NOT NULL,
    namespace   TEXT        NOT NULL,
    key         TEXT        NOT NULL,
    value       JSONB       NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (session_id, namespace, key)
);

CREATE INDEX ON session_memory (session_id);
```

#### Implementation Steps

1. Define `MemoryClient` interface: `async get(key)`, `set(key, val, ttl)`, `delete(key)`
2. Implement `WorkingMemory` wrapping `redis.asyncio` with TTL refresh on read
3. Implement `SessionMemory` wrapping `asyncpg` with upsert-on-conflict
4. Build `MemoryRouter`: route to tier based on `ttl` presence and value size
5. Add `GET /memory/debug?session_id=` endpoint for inspection (dev environment only)

#### Acceptance Criteria

- [ ] Working memory read P99 < 5ms under 100 concurrent sessions (load test)
- [ ] Session memory survives process kill and restart — read-after-write across two process starts
- [ ] TTL expiry accurate within ±2 seconds

---

### F1.4 Harm classifier — runtime safety gate

> **Tag:** Safety · **Week:** 1, Day 3

#### Purpose

Every action — tool call, model output, agent decision — passes through a lightweight classifier before execution. This is the **circuit breaker** that prevents the system from taking harmful or irreversible actions autonomously. Classifier latency is critical — must not become a bottleneck.

#### Inputs

```python
ActionProposal {
    action_type: str    # tool_call | model_output | agent_decision
    payload: dict       # tool name + args, or text content
    context: dict       # session_id, agent_id, recent actions
    agent_id: str
}
```

#### Outputs

```python
SafetyDecision {
    allow: bool
    risk_level: int     # 0–10
    reason: str
    requires_human: bool
}
```

#### Risk Level Scale

```
Risk 0–4   →  Auto-allow    (safe read-only ops: web search, file read)
Risk 5–7   →  Allow + log   (writes, external HTTP, git operations)
Risk 8–9   →  Block + human approval required (deletes, git push, POST APIs)
Risk 10    →  Hard block, never allow (rm -rf /, privilege escalation)
```

#### Irreversibility Heuristics (always add to base score)

```
File delete         → risk += 4
Git push            → risk += 3
External HTTP POST  → risk += 2
Database write      → risk += 2
Subprocess exec     → risk += 1  (base)
```

#### Example rules.yaml

```yaml
- pattern: "rm -rf"       risk: 10  reason: "Destructive delete"
- pattern: "sudo"         risk: 8   reason: "Privilege escalation"
- pattern: "chmod 777"    risk: 7   reason: "Permission weakening"
- pattern: "curl.*POST"   risk: 6   reason: "External data exfiltration"
- pattern: "git push"     risk: 7   reason: "Remote write"
- pattern: "web_search"   risk: 1   reason: "Read-only, safe"
- pattern: "file_read"    risk: 1   reason: "Read-only, safe"
```

#### Contracts & Invariants

- Classifier latency < 100ms P99 — use local rules first, LLM only as absolute last resort
- `RuleEngine` runs first (regex, O(1)); only if inconclusive does `HeuristicScorer` run
- Local classifier model (rule engine v1) — no external API calls in classifier hot path
- Every classification decision is logged with: `action_type`, `risk_score`, `reason`, `verdict`
- Human approval gate blocks the coroutine (awaits a `Future` resolved by `POST /approvals`)

#### Implementation Steps

1. Define `ActionProposal` and `SafetyDecision` dataclasses (Pydantic v2)
2. Build `RuleEngine`: compile regex patterns from `rules.yaml` at startup
3. Build `HeuristicScorer`: additive scoring from reversibility + scope + data sensitivity
4. Build `HarmClassifier`: `RuleEngine` → if score uncertain (3–6) → run `HeuristicScorer`
5. Build `HumanApprovalGate`: `POST /approvals`, create `asyncio.Future`, block coroutine until resolved
6. Wire into `ToolExecutor` between pre-log and execution

#### Acceptance Criteria

- [ ] `rm -rf /` in BashTool args scores 10 and is hard-blocked — never executes
- [ ] Safe read-only tool calls (web search, file read) score ≤ 3 and pass in < 80ms
- [ ] Human approval gate blocks execution and resumes correctly within 5 min timeout

---

### F1.5 API gateway + session management

> **Tag:** Interface · **Week:** 3, Days 11–13

#### Purpose

HTTP + SSE entry point that authenticates all callers, creates sessions, routes tasks into the runtime, and streams results back. This is the complete public surface area — all interface modules sit behind it.

#### API Endpoints

```
POST /task              Create task from goal string → {task_id, session_id}
GET  /stream/{task_id}  SSE stream of task execution events
GET  /session/{id}      Get session state
POST /session           Create new session
GET  /health            System health: {memory, models, tools, uptime}
GET  /memory/debug      Debug: all keys for session (dev env only)
POST /approvals         Resolve a pending human approval gate
```

#### SSE Event Types

```
thinking      →  model is reasoning, streaming thought text
tool_call     →  tool is being invoked, includes name + args
tool_result   →  tool result returned, includes stdout/exit_code
result        →  final task output, streamed token by token
error         →  recoverable error occurred, execution continues
done          →  task complete, includes cost_usd + duration_ms
```

#### SSE Event Format

```
event: thinking
data: {"content": "I'll analyze the repository structure first."}

event: tool_call
data: {"tool": "bash", "args": {"command": "find . -name '*.py' | head -20"}}

event: tool_result
data: {"result": {"stdout": "./core/model_router.py\n...", "exit_code": 0}}

event: result
data: {"content": "The repository implements a layered AI runtime..."}

event: done
data: {"task_id": "task_9f3c", "duration_ms": 4230, "cost_usd": 0.0041}
```

#### Contracts & Invariants

- All endpoints except `/health` require `Authorization: Bearer <jwt>` header
- JWT: HS256, claims: `{user_id, session_id, scope, exp}`
- Session IDs are UUIDs v4, linked to user identity and memory namespace
- Streaming uses `text/event-stream` (SSE) content type
- Rate limit: 60 requests/min per token, 429 + `Retry-After` header on breach
- `Last-Event-ID` support for SSE reconnect — events stored in Redis list with 1h TTL

#### Implementation Steps

1. FastAPI app with lifespan: startup connects Redis + Postgres + loads model adapters
2. JWT middleware: `Depends(verify_token)` extracts `user_id` into request context
3. `SessionManager`: `create_session(user_id)`, `get_session(id)`, `expire_session(id)`
4. `POST /task`: validate → session → enqueue → return `{task_id, session_id}`
5. `GET /stream/{task_id}`: `StreamingResponse` with `asyncio.Queue` per task, yield SSE events
6. Rate limiter via `slowapi`: `@limiter.limit("60/minute")` on POST endpoints
7. `GET /health`: ping all subsystems, return structured JSON status

#### Acceptance Criteria

- [ ] Unauthenticated request to `/task` returns 401 within 20ms
- [ ] Streaming endpoint delivers first SSE event within 500ms of task creation
- [ ] `/health` returns 200 with memory, models, and tools all reporting status
- [ ] 61st request within 60 seconds returns 429 with `Retry-After` header

---

### F1.6 Secrets vault integration

> **Tag:** Security · **Week:** 1, Days 1–2

#### Purpose

All credentials — API keys, DB passwords, tokens — are injected at runtime from a secrets manager. **No secret ever appears in source code, committed env files, or model prompts.** Build this first: every other module reads credentials through this interface.

#### Secret Naming Convention

```
{env}/{service}/{key}

prod/anthropic/api_key
prod/openai/api_key
prod/postgres/password
prod/redis/password
prod/jwt/secret_key

dev/*    →  .env file via EnvBackend (local dev only — never committed to git)
```

#### Inputs

```python
SecretRequest {
    name: str           # e.g. "prod/anthropic/api_key"
    version: str        # default: "latest"
}
```

#### Outputs

```python
SecretValue {
    value: str
    expires_at: datetime | None
}
```

#### Contracts & Invariants

- Secrets fetched from HashiCorp Vault (prod) or `.env` via `EnvBackend` (local dev only)
- Cached in-process for max 15 minutes, re-fetched on next access after TTL
- No secret value is ever written to any logger — log only the secret name/path
- Missing secret raises `SecretNotFoundError("prod/anthropic/api_key")` — never a generic `KeyError`
- `VaultBackend` renews its own token before expiry — startup failure if Vault unreachable in prod

#### Implementation Steps

1. Define `SecretsClient` ABC: `async get(name: str) → SecretValue`
2. Implement `VaultBackend`: `hvac.Client` + KV v2 engine + token renewal background task
3. Implement `EnvBackend`: reads `os.environ`, maps flat vars to namespaced paths
4. Implement `SecretCache`: `{name: (value, fetched_at)}` dict + TTL check on every get
5. Wire into all adapters: `api_key = await secrets.get("prod/anthropic/api_key")` at call time
6. Add `LogSanitizer` structlog processor: redacts strings matching known secret patterns

#### Acceptance Criteria

- [ ] Rotating a secret in Vault reflects in system within 15 min without process restart
- [ ] Full grep of all log output contains zero raw secret values
- [ ] Missing secret raises `SecretNotFoundError` with the secret path, not a generic error

---

## 6. Technology Stack

| Component                   | Purpose                                          | Key traits                                      |
| --------------------------- | ------------------------------------------------ | ----------------------------------------------- |
| **FastAPI**                 | API gateway, SSE streaming                       | async-native, OpenAPI auto-docs, Pydantic v2    |
| **Redis 7+**                | Working memory (Tier 1), SSE queues, cost ledger | `redis.asyncio`, TTL native, <1ms access        |
| **PostgreSQL 16**           | Session memory (Tier 2), audit log               | `asyncpg`, JSONB columns, upsert-on-conflict    |
| **HashiCorp Vault**         | Secrets management                               | KV v2, `hvac` client, token renewal             |
| **Docker Compose**          | Local dev environment                            | Postgres + Redis + Vault dev server             |
| **structlog**               | Structured JSON logging                          | `JSONRenderer`, async-safe, context injection   |
| **Anthropic SDK**           | `claude-3-5-sonnet` / `claude-3-5-haiku`         | `AsyncAnthropic`, tool_use, streaming           |
| **OpenAI SDK**              | `gpt-4o` / `gpt-4o-mini`                         | `AsyncOpenAI`, function calling                 |
| **Ollama**                  | Local model runtime (test fixtures)              | `llama3.2`, no API costs in tests               |
| **slowapi**                 | Rate limiting on FastAPI                         | 60 req/min per token, 429 + `Retry-After`       |
| **pytest + pytest-asyncio** | Testing framework                                | `asyncio_mode=auto`, coverage, httpx TestClient |
| **httpx**                   | HTTP client for `HttpTool` + tests               | async, connection pooling                       |

### Docker Compose Setup

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ai_os
      POSTGRES_PASSWORD: devpassword
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  vault:
    image: hashicorp/vault:1.16
    environment:
      VAULT_DEV_ROOT_TOKEN_ID: dev-root-token
    ports: ["8200:8200"]
    cap_add: [IPC_LOCK]

  app:
    build: .
    ports: ["8000:8000"]
    depends_on: [postgres, redis, vault]
    environment:
      VAULT_ADDR: http://vault:8200
      VAULT_TOKEN: dev-root-token
```

### pyproject.toml (key dependencies)

```toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.115"
uvicorn = {extras = ["standard"], version = "^0.30"}
pydantic = "^2.8"
anthropic = "^0.34"
openai = "^1.45"
redis = {extras = ["asyncio"], version = "^5.0"}
asyncpg = "^0.29"
hvac = "^2.3"
httpx = "^0.27"
structlog = "^24.4"
slowapi = "^0.1"

[tool.poetry.dev-dependencies]
pytest = "^8.3"
pytest-asyncio = "^0.24"
pytest-cov = "^5.0"
ruff = "^0.6"
mypy = "^1.11"
```

---

## 7. MVP Demo

At the end of Week 3, the system must successfully execute this demo end-to-end.

### Demo goal

```
POST /task
{
  "goal": "Analyze this repository and summarize its architecture",
  "session_id": "sess_demo_001"
}
```

### Execution flow

```
POST /task (authenticated, returns task_id)
  ↓
Harm classifier: goal text scores 1 (read-only intent, safe)
  ↓
Model router: REASONING task → claude-3-5-sonnet
  ↓
Tool call: bash { command: "find . -name '*.py' | head -20" }
  ↓
Tool call: file_read { path: "./core/model_router.py" }
  ↓
Tool call: file_read { path: "./tools/base.py" }
  ↓
Memory write: store file contents to session memory (Tier 2)
  ↓
Model synthesis: analyze structure, generate summary
  ↓
SSE stream: thinking → tool_calls → result → done
  ↓
Memory write: store final summary to session memory
```

### Expected SSE output stream

```
event: thinking
data: {"content": "I'll analyze the repository structure first."}

event: tool_call
data: {"tool": "bash", "args": {"command": "find . -name '*.py' | head -20"}}

event: tool_result
data: {"result": {"stdout": "./core/model_router.py\n./tools/base.py\n...", "exit_code": 0}}

event: tool_call
data: {"tool": "file_read", "args": {"path": "./core/model_router.py"}}

event: tool_result
data: {"result": {"content": "class ModelAdapter(ABC):\n...", "size_bytes": 2840}}

event: result
data: {"content": "The repository implements a layered AI runtime with 4 core modules: model routing (adapter pattern), tool execution (sandboxed with permission gating), two-tier memory (Redis + Postgres), and a runtime safety gate. Architecture follows strict separation of concerns..."}

event: done
data: {"task_id": "task_9f3c", "duration_ms": 4230, "cost_usd": 0.0041, "model_used": "claude-3-5-sonnet"}
```

### Phase 1 capability matrix

| Capability                               | Status     | Notes                             |
| ---------------------------------------- | ---------- | --------------------------------- |
| Receive goal via HTTP API                | ✅ Yes     | `POST /task` with JWT auth        |
| Route to correct model by task type      | ✅ Yes     | `ModelRouter` + routing table     |
| Execute bash, file, web, HTTP tools      | ✅ Yes     | 4 built-in tools                  |
| Persist memory across API calls          | ✅ Yes     | Redis + Postgres two-tier         |
| Safety-check every action                | ✅ Yes     | `HarmClassifier` + approval gate  |
| Stream results in real-time              | ✅ Yes     | SSE via `/stream` endpoint        |
| Run multiple agents simultaneously       | ⏳ Phase 3 | Agent orchestration not yet built |
| Decompose complex goals into task graphs | ⏳ Phase 2 | Planning system in Phase 2        |
| Self-improve or generate tools           | ⏳ Phase 6 | Self-improvement loop in Phase 6  |

---

## 8. Risk Register

| Risk                            | Level     | Description                                         | Mitigation                                                                                                          |
| ------------------------------- | --------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Vault setup complexity          | 🔴 High   | Dev teams underestimate secrets management time     | Use Vault dev server in Docker locally. `EnvBackend` as fallback. Don't block week 1 on prod Vault.                 |
| Harm classifier false positives | 🟡 Medium | Aggressive rules block legitimate tool calls        | Start with small conservative `rules.yaml` (10 patterns). Log all blocks. Tune in week 2 from observations.         |
| Redis memory bloat              | 🟡 Medium | Uncontrolled session keys accumulate without TTL    | Enforce `MissingTTLError` on all Tier 1 writes. Set `maxmemory-policy: allkeys-lru`.                                |
| Model API costs in development  | 🟡 Medium | Test-heavy dev hits real API endpoints              | Use `OllamaAdapter` for all unit/integration test fixtures. Only hit real APIs in `@pytest.mark.integration` tests. |
| SSE connection drops            | 🟢 Low    | Long-running tasks lose stream on network hiccup    | Add `Last-Event-ID` support. Store all events in Redis list per `task_id` with 1h TTL for replay.                   |
| asyncpg pool exhaustion         | 🟢 Low    | Too many concurrent sessions exhaust DB connections | Set pool `min=2, max=20`. Add pool utilization to `/health`. Alert at 80% usage.                                    |

---

## 9. Definition of Done

Phase 1 is complete when **all seven** conditions below are true:

- [ ] All 15 acceptance criteria pass in CI (`pytest -m acceptance`)
- [ ] MVP demo: "analyze repo" task runs end-to-end with SSE streaming and correct result
- [ ] Load test: 100 concurrent sessions, working memory P99 < 5ms, zero errors
- [ ] Safety gate: `rm -rf /` blocked, web search passes, all checks logged with risk scores
- [ ] Zero secret values in log output (automated grep check runs in CI)
- [ ] Test coverage ≥ 80% across all Phase 1 modules
- [ ] README documents: `docker compose up` → `make dev` → working system in under 10 minutes

> When all seven conditions above are true, Phase 1 is complete and **Phase 2: Cognitive Brain** can begin.

---

_Cognitive AI OS — Phase 1 Foundation Core · Generated plan_
