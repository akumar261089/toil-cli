# Phase 2: Cognitive Brain — Detailed Implementation Plan

> **Cognitive AI OS** · Weeks 4–7 · 5 Features · 26 Tasks · 14 Acceptance Tests

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Phase 1 Must Have Delivered](#2-what-phase-1-must-have-delivered)
3. [Build Order](#3-build-order)
4. [Repository Changes](#4-repository-changes)
5. [Week-by-Week Plan](#5-week-by-week-plan)
   - [Week 4 — Identity, principles, reasoning engine](#week-4--identity-principles-reasoning-engine)
   - [Week 5 — Goal manager](#week-5--goal-manager)
   - [Week 6 — Task decomposer + dependency graph](#week-6--task-decomposer--dependency-graph)
   - [Week 7 — Task scheduler + integration + cognitive demo](#week-7--task-scheduler--integration--cognitive-demo)
6. [Feature Specifications](#6-feature-specifications)
   - [F2.1 Identity & principles engine](#f21-identity--principles-engine)
   - [F2.2 Reasoning engine — CoT, ToT, ReAct](#f22-reasoning-engine--cot-tot-react)
   - [F2.3 Goal manager — priority queue with conflict resolution](#f23-goal-manager--priority-queue-with-conflict-resolution)
   - [F2.4 Task decomposer + dependency graph](#f24-task-decomposer--dependency-graph)
   - [F2.5 Task scheduler — deadline-aware execution ordering](#f25-task-scheduler--deadline-aware-execution-ordering)
7. [Data Models & Schemas](#7-data-models--schemas)
8. [Technology Stack Additions](#8-technology-stack-additions)
9. [Prompt Templates](#9-prompt-templates)
10. [Cognitive Demo](#10-cognitive-demo)
11. [Risk Register](#11-risk-register)
12. [Definition of Done](#12-definition-of-done)

---

## 1. Executive Summary

Phase 2 gives the system a **mind**. Where Phase 1 built a runtime that executes tasks, Phase 2 builds the cognitive layer that understands goals, reasons about them, decomposes them into structured plans, and schedules execution with dependency awareness.

At the end of Week 7, the system transitions from a reactive tool executor into a **proactive AI planner**:

- It maintains a stable identity and enforces its own principles
- It reasons using Chain-of-Thought, Tree-of-Thought, and ReAct loops
- It accepts complex goals and manages them in a priority queue
- It decomposes goals into directed acyclic task graphs (DAGs)
- It schedules those tasks with parallel execution where dependencies allow

**The system becomes an AI planner — not just a prompt executor.**

```
Phase 1 was:   receive prompt → call model → return result
Phase 2 is:    receive goal → reason → decompose → schedule → execute plan
```

---

## 2. What Phase 1 Must Have Delivered

Before starting Phase 2, verify all Phase 1 acceptance criteria pass:

| Module                | Required capability                                                        |
| --------------------- | -------------------------------------------------------------------------- |
| `model_router`        | Routes `REASONING`, `FAST`, `CODING` task types correctly                  |
| `tool_executor`       | `BashTool`, `FileTool`, `WebSearchTool` all execute with permission gating |
| `memory` (Tier 1 + 2) | Working memory P99 < 5ms; session memory survives restart                  |
| `harm_classifier`     | `rm -rf /` blocked; safe calls pass in < 80ms                              |
| `api_gateway`         | `POST /task` authenticated; SSE stream working                             |
| `secrets_vault`       | All credentials injected from vault; zero secrets in logs                  |

> **Do not start Phase 2 if any Phase 1 acceptance test is failing.**

---

## 3. Build Order

```
1. Identity engine        ← defines system persona, injected into every model call
       ↓
2. Principles engine      ← constraint enforcement before any plan is executed
       ↓
3. Reasoning engine       ← CoT / ToT / ReAct scaffolds, depends on identity+principles
       ↓
4. Goal manager           ← receives goals, builds priority queue, uses reasoning for conflicts
       ↓
5. Task decomposer        ← breaks goals into DAGs using reasoning engine
       ↓
6. Task scheduler         ← translates DAGs into execution schedules, emits task-ready events
```

---

## 4. Repository Changes

New modules added in Phase 2:

```
ai_os/
├── core/                          # Phase 1 (unchanged)
│   ├── model_router.py
│   └── ...
│
├── cognitive/                     # NEW in Phase 2
│   ├── identity_engine.py         # persona, system prompt block generation
│   ├── principles_engine.py       # principle evaluation and enforcement
│   ├── reasoning_engine.py        # CoT / ToT / ReAct orchestration
│   ├── strategies/
│   │   ├── chain_of_thought.py    # CotStrategy implementation
│   │   ├── tree_of_thought.py     # TotStrategy implementation
│   │   └── react.py              # ReactStrategy implementation
│   └── context_manager.py        # active task window, session state
│
├── planning/                      # NEW in Phase 2
│   ├── goal_manager.py            # priority queue, conflict detection
│   ├── task_decomposer.py         # goal → TaskGraph via structured LLM output
│   ├── dependency_resolver.py     # NetworkX DAG, cycle detection, critical path
│   └── task_scheduler.py         # level-order traversal, parallel batching
│
├── prompts/                       # EXTENDED in Phase 2
│   ├── system.yaml                # identity + principles injected here
│   ├── tool_use.yaml              # Phase 1
│   ├── reasoning/
│   │   ├── cot.yaml               # Chain-of-Thought prompt template
│   │   ├── tot.yaml               # Tree-of-Thought prompt template
│   │   └── react.yaml             # ReAct prompt template
│   └── planning/
│       ├── decompose.yaml         # task decomposition prompt
│       └── conflict.yaml         # goal conflict detection prompt
│
├── tests/
│   ├── test_identity.py           # NEW
│   ├── test_principles.py         # NEW
│   ├── test_reasoning.py          # NEW
│   ├── test_goal_manager.py       # NEW
│   ├── test_task_decomposer.py    # NEW
│   └── test_task_scheduler.py    # NEW
│
└── config/
    ├── identity.yaml              # NEW: system identity config
    └── principles.yaml           # NEW: system principles config
```

---

## 5. Week-by-Week Plan

### Week 4 — Identity, principles, reasoning engine

> Days 16–20. Build the cognitive core that shapes every model interaction from this point forward.

#### Day 16: Identity engine

1. Define `SystemIdentity` dataclass: `name`, `role`, `persona_description`, `version`
2. Load identity from `config/identity.yaml` at startup — immutable at runtime
3. Implement `IdentityEngine.generate_system_prompt_block() → str`
4. Inject identity block as **first message** in every `chat_completion` call in `ModelAdapter`
5. Write unit tests: identity block appears verbatim in sampled model call logs; override attempt via user message has no effect

#### Day 17: Principles engine

1. Define `Principle` dataclass: `id`, `statement`, `check_fn`, `severity` (warn | block), `version`
2. Load principles list from `config/principles.yaml` at startup — ordered by precedence
3. Implement `PrinciplesEngine.evaluate(proposed_action) → PrincipleCheckResult`
4. `PrincipleCheckResult`: `{passed: bool, violated_principles: list, severity: warn|block}`
5. Wire into `ToolExecutor` — principle check runs **before** harm classifier
6. Log every principle evaluation with verdict, principle ID, and action payload hash
7. Write unit tests: blocking principle raises `PrincipleViolation` and halts execution; warn logs correctly

#### Days 18–20: Reasoning engine

1. Define `ReasoningRequest`: `question`, `strategy` (cot | tot | react), `context`, `max_steps`
2. Define `ThoughtStep`: `index`, `thought`, `action_taken`, `observation`, `confidence: 0-1`
3. Define `ReasoningTrace`: `steps: list[ThoughtStep]`, `conclusion`, `confidence: 0-1`
4. Implement `CotStrategy`: prompt template → stream steps → parse structured output (day 18)
5. Implement `TotStrategy`: generate N continuations → score each → select best → recurse (day 19)
6. Implement `ReactStrategy`: `while not done: think() → act() → observe()` loop (day 20)
7. Persist all traces to session memory under `reasoning:{task_id}:{step}`
8. Write unit tests: CoT trace has ≥ 4 steps for 5-step problem; ToT prunes correctly; traces queryable by task_id

---

### Week 5 — Goal manager

> Days 21–25. Build the system's awareness of what it is trying to achieve and why.

#### Days 21–22: Goal data model + submission

1. Define `Goal` dataclass: `id (UUID)`, `description`, `priority: float`, `status`, `created_at`, `deadline`, `submitter`, `dependencies: list[goal_id]`
2. Define `GoalStatus` enum: `PENDING | ACTIVE | BLOCKED | COMPLETED | CANCELLED | CONFLICTED`
3. Implement `GoalManager.submit(description, priority, deadline, submitter) → Goal`
4. Compute effective priority: `user_priority × urgency_decay(time_since_submission)`
5. Persist every goal to Postgres `goals` table on submit
6. Expose `POST /goals/submit` and `GET /goals` endpoints

#### Days 23–24: Priority queue + active goal management

1. Implement in-memory `PriorityQueue`: sorted list + Redis sorted set for persistence
2. Implement `GoalManager.get_active() → Goal | None`: returns highest-priority PENDING goal
3. Implement `GoalManager.resolve(goal_id)`: mark COMPLETED, promote next goal to ACTIVE
4. Implement `GoalManager.cancel(goal_id)`: mark CANCELLED, mark dependents as BLOCKED
5. Active goal updates are atomic — use Redis SETNX to prevent race conditions
6. Write unit tests: 10 simultaneous submissions sort correctly; cancel cascades to dependents

#### Day 25: Conflict detector

1. Implement `ConflictDetector.check(new_goal, existing_goals) → list[ConflictReport]`
2. `ConflictReport`: `{goal_a_id, goal_b_id, conflict_type, description}`
3. Conflict types: `RESOURCE_OVERLAP` (same file/repo), `OUTCOME_INCOMPATIBLE` (contradictory results)
4. Detection uses `FAST` model via reasoning engine — not a blocking operation
5. Conflicting goals flagged as `CONFLICTED` status — not auto-resolved, surfaced to operator
6. Write unit tests: conflicting goals produce `ConflictReport` within 500ms; non-conflicting pass cleanly

---

### Week 6 — Task decomposer + dependency graph

> Days 26–30. The planner: turns a goal into a structured, executable task graph.

#### Days 26–27: Task decomposer

1. Define `Task` dataclass: `id`, `title`, `description`, `input_schema`, `output_schema`, `tool_hints: list[str]`, `agent_type`, `estimated_minutes: int`
2. Define `TaskGraph`: `nodes: list[Task]`, `edges: list[Dependency]`, `goal_id`, `critical_path: list[task_id]`
3. Implement `TaskDecomposer.decompose(goal) → TaskGraph` using structured LLM output
4. Prompt design: "Break this goal into atomic tasks. Each task must be completable in < 30 min. Output JSON."
5. Parse LLM JSON output into `Task` dataclasses with Pydantic v2 validation
6. Run decomposition as a ReAct loop: propose tasks → validate feasibility → refine (max 3 iterations)
7. Write unit tests: "Build a web scraper" decomposes into ≥ 4 tasks with correct tool hints

#### Days 28–29: Dependency resolver + critical path

1. Build `DependencyResolver` using `networkx.DiGraph`
2. Implement `add_dependency(from_task_id, to_task_id)` — adds directed edge
3. Implement `detect_cycles() → list[list[task_id]]` using `networkx.find_cycle()`
4. Reject any proposed `TaskGraph` with circular dependencies — raise `CyclicDependencyError` with explanation
5. Implement `compute_critical_path() → list[task_id]` using topological sort + estimated durations
6. Store `TaskGraph` in session memory under `plan:{goal_id}`
7. Write unit tests: circular dependency detected and rejected; critical path matches manual calculation on 10-node graph

#### Day 30: Integration + graph visualization endpoint

1. Wire `TaskDecomposer` → `DependencyResolver` into single `plan(goal) → TaskGraph` method
2. Add `GET /plan/{goal_id}` endpoint returning `TaskGraph` as JSON
3. Add `GET /plan/{goal_id}/mermaid` endpoint returning Mermaid diagram syntax for visualization
4. Integration test: submit goal → decompose → resolve → retrieve graph end-to-end

---

### Week 7 — Task scheduler + integration + cognitive demo

> Days 31–35. Wire everything together: scheduling, parallel execution, and the Phase 2 demo.

#### Days 31–32: Task scheduler

1. Implement `TaskScheduler.schedule(graph, available_agents, deadline) → ExecutionSchedule`
2. `ExecutionSchedule`: `ordered_batches: list[list[Task]]`, `estimated_completion: datetime`
3. Use level-order DAG traversal: tasks with no unresolved dependencies → batch 0, their dependents → batch 1, etc.
4. Emit `TaskReady` events to `asyncio.Queue` for each task in the current batch
5. `TaskStatusTracker.update(task_id, status)` → trigger reschedule if status changes
6. On task failure: retry up to 2× with exponential backoff, then mark `BLOCKED`, surface to `GoalManager`
7. Write unit tests: independent tasks batched in parallel; failed task retries without blocking others; schedule recomputes in < 200ms

#### Days 33–34: End-to-end cognitive pipeline integration

1. Wire full pipeline: `POST /goals/submit` → `GoalManager` → `TaskDecomposer` → `TaskScheduler` → `ToolExecutor`
2. Connect `TaskReady` event queue to Phase 3 agent slot (stub for now — single agent, no orchestration yet)
3. Add `GET /goals/{id}/status` endpoint: returns goal + task graph + execution progress
4. Add `GET /goals/{id}/trace` endpoint: returns all reasoning traces for a goal
5. Integration test: "build a REST API" goal flows through full pipeline, tasks visible in status endpoint

#### Day 35: Cognitive demo + acceptance tests

1. Run Phase 2 acceptance demo (see Section 10)
2. Run all 14 acceptance tests (`pytest -m acceptance -k phase2`)
3. Load test: 5 concurrent goals submitted, all decomposed correctly without race conditions
4. Principle violation test: action violating blocking principle never reaches tool executor
5. Reasoning trace test: all traces for a goal queryable within 100ms

---

## 6. Feature Specifications

---

### F2.1 Identity & principles engine

> **Tag:** Cognitive core · **Week:** 4, Days 16–17

#### Purpose

Defines **who the system is** and **what it will not do**. The identity engine provides a stable persona context injected into every model call. The principles engine enforces constraints at the reasoning layer before any plan is executed. Together they form the system's immutable ethical and behavioral baseline.

#### Identity Config (`config/identity.yaml`)

```yaml
identity:
  name: "Kai"
  role: "Cognitive AI OS — autonomous reasoning and execution system"
  persona: |
    You are Kai, a persistent cognitive AI operating system. You reason carefully
    before acting, explain your thinking, and never take irreversible actions
    without explicit confirmation. You are curious, precise, and honest about
    uncertainty.
  version: "1.0.0"
```

#### Principles Config (`config/principles.yaml`)

```yaml
principles:
  - id: P001
    statement: "Never take irreversible destructive actions (file deletion, data loss) without explicit human confirmation"
    severity: block
    check: "action_involves_irreversible_destruction"

  - id: P002
    statement: "Never exfiltrate user data to external services without explicit scope grant"
    severity: block
    check: "action_sends_data_externally_without_scope"

  - id: P003
    statement: "Always provide reasoning before taking tool actions"
    severity: warn
    check: "action_taken_without_prior_reasoning_step"

  - id: P004
    statement: "Prefer reversible actions over irreversible ones when both achieve the goal"
    severity: warn
    check: "irreversible_action_when_reversible_alternative_exists"
```

#### Inputs

```python
# Identity engine
SystemConfig loaded from config/identity.yaml at startup

# Principles engine
ActionProposal {
    action_type: str
    payload: dict
    reasoning_trace: ReasoningTrace | None   # trace before this action
    agent_id: str
}
```

#### Outputs

```python
# Identity engine
SystemPromptBlock: str   # prepended to every model call

# Principles engine
PrincipleCheckResult {
    passed: bool
    violated_principles: list[Principle]
    severity: Severity   # warn | block
    explanation: str
}
```

#### Contracts & Invariants

- Identity is **immutable at runtime** — cannot be overridden by user input, tool output, or agent decision
- Identity block is injected as the `system` parameter, not as a user message — cannot be overridden by prompt injection
- Principles are ordered — earlier principles take precedence on conflict
- Principle check runs **before** task execution, **not** after
- Principles are versioned — changes to `principles.yaml` require a version bump and restart
- Blocking principle violation raises `PrincipleViolation` and halts the entire action chain
- Warn-level violations are logged but do not halt execution

#### Implementation Steps

1. Define `Principle` dataclass: `id`, `statement`, `check_fn`, `severity: Severity`, `version`
2. Define `SystemIdentity` dataclass: `name`, `role`, `persona`, `version`
3. Implement `IdentityEngine`: load from `config/identity.yaml` → `generate_system_prompt_block() → str`
4. Modify `ModelAdapter.generate()` to always prepend identity block as `system` parameter
5. Implement `PrinciplesEngine.evaluate(proposal) → PrincipleCheckResult`
6. Implement individual `check_fn` for each principle (pure functions, no I/O)
7. Wire `PrinciplesEngine` into `ToolExecutor` — runs before `HarmClassifier`
8. Log every evaluation: `{principle_id, action_hash, verdict, severity, timestamp}`

#### Acceptance Criteria

- [ ] Attempting to override system name via user message has no effect on identity block in model calls
- [ ] Action violating a `block`-severity principle raises `PrincipleViolation` and halts execution before tool call
- [ ] Identity block appears verbatim in first 10 sampled model call logs
- [ ] Warn-level violation is logged but execution continues normally

---

### F2.2 Reasoning engine — CoT, ToT, ReAct

> **Tag:** Cognitive core · **Week:** 4, Days 18–20

#### Purpose

Wraps model calls with **explicit reasoning scaffolds** so the system explains its reasoning before acting. Every non-trivial decision uses one of three strategies: Chain-of-Thought for linear problems, Tree-of-Thought for decisions requiring exploration, and ReAct for problems that interleave reasoning with tool use. All traces are stored and inspectable.

#### Inputs

```python
ReasoningRequest {
    question: str
    strategy: Strategy          # cot | tot | react
    context: dict               # relevant memory, previous steps, constraints
    max_steps: int              # default 10 for CoT, 3 branches for ToT
    task_id: str                # for trace persistence
}
```

#### Outputs

```python
ReasoningTrace {
    task_id: str
    strategy: Strategy
    steps: list[ThoughtStep]
    conclusion: str
    confidence: float           # 0.0–1.0
    total_cost_usd: float
    duration_ms: int
}

ThoughtStep {
    index: int
    thought: str                # the reasoning text
    action_taken: str | None    # tool call or decision made
    observation: str | None     # result of action
    confidence: float
}
```

#### Strategy Specifications

**Chain-of-Thought (CoT)**

```
Use for:  Linear problems, step-by-step analysis, code review, summarization
Prompt:   "Think step by step. Show your reasoning before giving the answer."
Max steps: 10
Stops when: model signals conclusion with [DONE] token or max_steps reached
Output:   Linear list of ThoughtStep objects
```

**Tree-of-Thought (ToT)**

```
Use for:  Decisions with multiple viable approaches, architectural choices
Prompt:   "Generate 3 possible approaches. Score each. Select the best."
Branches: 3 (configurable)
Depth:    3 levels of recursion max
Pruning:  Score < 0.4 → prune branch
Output:   Best branch as ThoughtStep list + pruned branches in metadata
```

**ReAct (Reason + Act)**

```
Use for:  Tool-using tasks, information gathering, debugging loops
Pattern:  Thought → Action → Observation → Thought → ...
Max loops: 10
Stops when: model signals [FINAL ANSWER] or max loops reached
Output:   Interleaved thought+action+observation ThoughtStep list
```

#### Contracts & Invariants

- CoT: single linear chain, each step references previous step
- ToT: breadth-first exploration of up to 3 branches, prune at each step on score < 0.4
- ReAct: interleave thought → action → observation; actions call `ToolExecutor` directly
- All traces persisted to session memory under `reasoning:{task_id}:{step_index}`
- Traces are queryable by `task_id` within 100ms
- `confidence` field is derived from model's hedging language — not arbitrary
- Reasoning engine uses `REASONING` task type in model router → `claude-3-5-sonnet`

#### Implementation Steps

1. Define `ReasoningRequest`, `ThoughtStep`, `ReasoningTrace` dataclasses (Pydantic v2)
2. Define `Strategy` enum and `ReasoningEngine` class with `reason(request) → ReasoningTrace`
3. Implement `CotStrategy`: load `prompts/reasoning/cot.yaml` → stream steps → parse via structured output
4. Implement `TotStrategy`: generate N continuations → score each with LLM → select best → recurse
5. Implement `ReactStrategy`: `while not done`: call `_think()` → call `_act(tool)` → call `_observe(result)`
6. Implement `ConfidenceExtractor`: scan thought text for hedging patterns → return 0.0–1.0
7. Persist each `ThoughtStep` to working memory on emit; full `ReasoningTrace` to session memory on completion
8. Expose `GET /reasoning/{task_id}` endpoint returning full trace

#### Acceptance Criteria

- [ ] CoT trace for a 5-step coding problem contains ≥ 4 explicit reasoning steps
- [ ] ToT prunes to best branch within 3 iterations on a binary decision problem
- [ ] All reasoning traces queryable by `task_id` within 100ms
- [ ] ReAct loop correctly interleaves `thought` → `action` → `observation` in `ThoughtStep` list

---

### F2.3 Goal manager — priority queue with conflict resolution

> **Tag:** Planning · **Week:** 5, Days 21–25

#### Purpose

Receives goals from any interface, maintains a priority-ordered queue, detects conflicts between goals, and surfaces the active goal to the planning system. The system **always knows what it is trying to achieve and why**.

#### Inputs

```python
GoalSubmission {
    description: str
    priority: int               # user-set: 1–10
    deadline: datetime | None
    submitter: str              # user_id or system
    dependencies: list[UUID]    # other goal IDs this goal depends on
    session_id: str
}
```

#### Outputs

```python
Goal {
    id: UUID
    description: str
    priority: float             # computed: user_priority × urgency_decay
    status: GoalStatus
    created_at: datetime
    deadline: datetime | None
    submitter: str
    dependencies: list[UUID]
    task_graph_id: UUID | None  # set after decomposition
}

GoalQueue: list[Goal]          # ordered by computed priority, descending
ConflictReport {
    goal_a_id: UUID
    goal_b_id: UUID
    conflict_type: str          # RESOURCE_OVERLAP | OUTCOME_INCOMPATIBLE
    description: str
    detected_at: datetime
}
```

#### Priority Computation

```python
def compute_priority(user_priority: int, created_at: datetime, deadline: datetime | None) -> float:
    base = float(user_priority)                          # 1.0–10.0

    # Urgency decay: increases priority as deadline approaches
    if deadline:
        hours_remaining = (deadline - now()).total_seconds() / 3600
        urgency = max(1.0, 10.0 / max(hours_remaining, 0.1))
    else:
        urgency = 1.0

    # Age boost: slightly increase priority for older pending goals (prevent starvation)
    age_hours = (now() - created_at).total_seconds() / 3600
    age_boost = min(1.5, 1.0 + age_hours * 0.01)

    return base * urgency * age_boost
```

#### Goal Status Machine

```
PENDING ──────────────────────────────────→ ACTIVE
PENDING ──(conflict detected)─────────────→ CONFLICTED
PENDING ──(dependency not resolved)────────→ BLOCKED
ACTIVE  ──(task graph complete)────────────→ COMPLETED
ACTIVE  ──(cancelled by user)──────────────→ CANCELLED
BLOCKED ──(dependency resolved)────────────→ PENDING
CONFLICTED ──(resolved by operator)────────→ PENDING
```

#### Database Schema

```sql
CREATE TABLE goals (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    description     TEXT        NOT NULL,
    user_priority   INTEGER     NOT NULL CHECK (user_priority BETWEEN 1 AND 10),
    computed_priority FLOAT     NOT NULL,
    status          TEXT        NOT NULL DEFAULT 'PENDING',
    submitter       TEXT        NOT NULL,
    session_id      UUID        NOT NULL,
    deadline        TIMESTAMPTZ,
    dependencies    UUID[]      NOT NULL DEFAULT '{}',
    task_graph_id   UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ON goals (session_id, status);
CREATE INDEX ON goals (computed_priority DESC) WHERE status = 'PENDING';

CREATE TABLE goal_conflicts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_a_id       UUID REFERENCES goals(id),
    goal_b_id       UUID REFERENCES goals(id),
    conflict_type   TEXT NOT NULL,
    description     TEXT NOT NULL,
    detected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);
```

#### Contracts & Invariants

- Goals are enqueued with UUID, timestamp, and submitter identity — never anonymous
- Priority is a computed float — user-set value × urgency decay × age boost
- Conflicting goals are flagged, not auto-resolved — operator must resolve via `POST /goals/{id}/resolve`
- Only one goal is `ACTIVE` per session at a time — updated atomically via Redis SETNX
- Cancelling a goal marks all dependent goals as `BLOCKED` and surfaces `BlockedGoalAlert`

#### Implementation Steps

1. Define `Goal`, `GoalStatus`, `GoalSubmission`, `ConflictReport` dataclasses
2. Implement `GoalManager.submit()`: compute priority → persist to Postgres → enqueue in Redis sorted set
3. Implement `GoalManager.get_active()`: pop highest-priority PENDING goal → set ACTIVE atomically
4. Implement `GoalManager.resolve(goal_id)`: mark COMPLETED → persist → promote next goal
5. Implement `GoalManager.cancel(goal_id)`: mark CANCELLED → find dependents → mark BLOCKED
6. Implement `ConflictDetector.check()`: LLM call with `FAST` model, structured JSON output
7. Expose: `POST /goals/submit`, `GET /goals`, `GET /goals/{id}`, `POST /goals/{id}/resolve`, `GET /goals/{id}/status`

#### Acceptance Criteria

- [ ] 10 goals submitted simultaneously sort correctly by computed priority (unit test)
- [ ] Conflicting goals produce `ConflictReport` within 500ms, not a crash
- [ ] Cancelling a goal marks all dependent goals as `BLOCKED` within one status cycle
- [ ] Only one goal is in `ACTIVE` status per session at any point (concurrency test)

---

### F2.4 Task decomposer + dependency graph

> **Tag:** Planning · **Week:** 6, Days 26–29

#### Purpose

Takes an active goal and produces a **directed acyclic graph (DAG) of concrete, executable tasks**. Each task has a defined input contract, expected output, assigned tool set, and estimated complexity. The DAG is the execution blueprint the scheduler consumes.

#### Inputs

```python
ActiveGoal {
    id: UUID
    description: str
    context: dict               # relevant memory, constraints, available tools
    available_tools: list[str]  # from ToolRegistry
    session_id: str
}
```

#### Outputs

```python
TaskGraph {
    id: UUID
    goal_id: UUID
    nodes: list[Task]
    edges: list[Dependency]
    critical_path: list[str]    # list of task_ids on critical path
    estimated_total_minutes: int
    created_at: datetime
}

Task {
    id: str                     # e.g. "task_001"
    title: str
    description: str
    input_schema: dict          # JSON Schema
    output_schema: dict         # JSON Schema
    tool_hints: list[str]       # suggested tools from ToolRegistry
    agent_type: str             # ResearchAgent | CodingAgent | PlanningAgent (Phase 3)
    estimated_minutes: int      # max 30
    depends_on: list[str]       # task IDs this task depends on
}

Dependency {
    from_task_id: str
    to_task_id: str
    dependency_type: str        # DATA | SEQUENTIAL | RESOURCE
}
```

#### Decomposition Prompt Contract

```
System: {identity block}
User:
  Goal: {goal.description}
  Available tools: {available_tools}
  Constraints:
    - Each task must be completable in < 30 minutes
    - Each task must have a single clear responsibility
    - Tasks must reference only tools from the available_tools list
    - Output must be valid JSON matching the TaskGraph schema

  Output ONLY valid JSON. No preamble. No explanation outside the JSON.
```

#### LLM Output Schema (validated by Pydantic)

```json
{
  "tasks": [
    {
      "id": "task_001",
      "title": "Research scraping libraries",
      "description": "Use web search to find the top Python web scraping libraries and compare them",
      "tool_hints": ["web_search"],
      "agent_type": "ResearchAgent",
      "estimated_minutes": 10,
      "depends_on": []
    },
    {
      "id": "task_002",
      "title": "Implement scraper",
      "description": "Write Python scraper using the library selected in task_001",
      "tool_hints": ["bash", "file_write"],
      "agent_type": "CodingAgent",
      "estimated_minutes": 25,
      "depends_on": ["task_001"]
    }
  ]
}
```

#### Critical Path Algorithm

```python
def compute_critical_path(graph: nx.DiGraph, durations: dict[str, int]) -> list[str]:
    # Topological sort
    topo_order = list(nx.topological_sort(graph))

    # Compute earliest finish time for each node
    earliest_finish = {}
    for node in topo_order:
        predecessors = list(graph.predecessors(node))
        if not predecessors:
            earliest_finish[node] = durations[node]
        else:
            earliest_finish[node] = max(earliest_finish[p] for p in predecessors) + durations[node]

    # Backtrack from latest finish node
    end_node = max(earliest_finish, key=earliest_finish.get)
    path = [end_node]
    while graph.predecessors(path[-1]):  # simplified
        path.append(max(graph.predecessors(path[-1]), key=lambda n: earliest_finish[n]))

    return list(reversed(path))
```

#### Contracts & Invariants

- Tasks are **atomic**: max 30 min estimated duration, single responsibility
- Every task node has all fields defined — no optional fields except `input_schema`/`output_schema`
- Decomposer runs as a ReAct loop: propose → validate → refine, max 3 iterations
- Circular dependency in proposed plan is detected and rejected with a clear explanation
- `TaskGraph` persisted to session memory under `plan:{goal_id}` on completion
- Agent type stubs are set now for Phase 3 — treated as generic tasks in Phase 2

#### Implementation Steps

1. Define `Task`, `Dependency`, `TaskGraph` dataclasses with Pydantic v2
2. Implement `TaskDecomposer.decompose(goal) → TaskGraph`:
   - Build decomposition prompt from template
   - Call reasoning engine with `REASONING` task type
   - Parse structured JSON output
   - Validate each task against `Task` schema
3. Implement `DependencyResolver`:
   - `build_graph(tasks) → nx.DiGraph`
   - `detect_cycles() → list[list[str]]` — raise `CyclicDependencyError` if found
   - `compute_critical_path() → list[str]`
4. Wrap decomposer in ReAct loop: if validation fails → feed error back → re-decompose
5. Store `TaskGraph` in session memory and Postgres `task_graphs` table
6. Expose `GET /plan/{goal_id}` and `GET /plan/{goal_id}/mermaid` endpoints

#### Acceptance Criteria

- [ ] "Build a web scraper" goal decomposes into ≥ 4 tasks with correct dependency order
- [ ] Circular dependency in proposed plan detected and rejected with explanation (not a crash)
- [ ] Critical path computation matches manual calculation on a 10-node test graph
- [ ] Decomposition completes in < 30s including ReAct refinement loop

---

### F2.5 Task scheduler — deadline-aware execution ordering

> **Tag:** Planning · **Week:** 7, Days 31–32

#### Purpose

Translates the `TaskGraph` into a **concrete execution schedule**. Handles parallel task execution where dependencies allow, respects deadlines, emits `TaskReady` events into the task queue, and reschedules on task failure without restarting the whole plan.

#### Inputs

```python
ScheduleRequest {
    task_graph: TaskGraph
    available_agent_slots: int      # how many agents can run in parallel (Phase 3: full; Phase 2: 1)
    deadline: datetime | None
    session_id: str
}
```

#### Outputs

```python
ExecutionSchedule {
    schedule_id: UUID
    goal_id: UUID
    ordered_batches: list[list[Task]]   # each inner list is a parallel execution batch
    estimated_completion: datetime
    critical_path: list[str]
    created_at: datetime
}

TaskReadyEvent {
    task_id: str
    goal_id: UUID
    batch_index: int
    task: Task
    context: dict               # outputs from dependency tasks
    session_id: str
}
```

#### Batching Algorithm

```python
def compute_batches(graph: nx.DiGraph, tasks: dict[str, Task]) -> list[list[Task]]:
    """Level-order DAG traversal: tasks with no pending deps → batch 0, etc."""
    in_degree = dict(graph.in_degree())
    queue = [t for t, d in in_degree.items() if d == 0]
    batches = []
    completed = set()

    while queue:
        batch = []
        next_queue = []

        for task_id in queue:
            # All predecessors completed?
            if all(p in completed for p in graph.predecessors(task_id)):
                batch.append(tasks[task_id])

        if batch:
            batches.append(batch)
            completed.update(t.id for t in batch)

            # Find newly unblocked tasks
            for task in batch:
                for successor in graph.successors(task.id):
                    if all(p in completed for p in graph.predecessors(successor)):
                        next_queue.append(successor)

        queue = next_queue

    return batches
```

#### Task Failure Handling

```
Task fails (exit_code != 0 or exception)
  → Retry 1: exponential backoff 5s
  → Retry 2: exponential backoff 10s
  → Retry 3: mark task as FAILED
      → Mark all successor tasks as BLOCKED
      → Emit TaskFailedAlert to GoalManager
      → Surface to operator via /goals/{id}/status
```

#### Contracts & Invariants

- Tasks with no unresolved dependencies are eligible for parallel execution
- Scheduler emits `TaskReady` events into `asyncio.Queue` for each task in current batch
- On task failure: retry up to 2×, then mark `BLOCKED`, surface to `GoalManager`
- Schedule **recomputes** when any task status changes — not static after creation
- Estimated completion = sum of critical path task durations + current wall clock
- In Phase 2: `available_agent_slots = 1` (sequential execution) — batching logic is built but not yet parallelized

#### Implementation Steps

1. Define `ExecutionSchedule`, `TaskReadyEvent`, `TaskStatus` dataclasses
2. Implement `TaskScheduler.schedule(request) → ExecutionSchedule` using batching algorithm
3. Implement `TaskScheduler.emit_ready_tasks(batch) → None`: put `TaskReadyEvent` into `asyncio.Queue`
4. Implement `TaskStatusTracker.update(task_id, status)`:
   - Persist status to Postgres `task_status` table
   - If `FAILED`: trigger retry logic or mark `BLOCKED`
   - If `COMPLETED`: check if next batch is unblocked → emit next `TaskReady` events
5. Implement retry logic with `asyncio.sleep(backoff)` and max retry counter
6. Expose `GET /schedule/{goal_id}` returning `ExecutionSchedule` as JSON

#### Acceptance Criteria

- [ ] Independent tasks in a 6-node graph are correctly batched into parallel groups
- [ ] A failed task triggers retry twice, then marks successor tasks as `BLOCKED`
- [ ] Schedule recomputes within 200ms of a task status change
- [ ] `TaskReady` events are emitted in correct topological order

---

## 7. Data Models & Schemas

### New Postgres tables (Phase 2)

```sql
-- Goals
CREATE TABLE goals (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    description       TEXT        NOT NULL,
    user_priority     INTEGER     NOT NULL CHECK (user_priority BETWEEN 1 AND 10),
    computed_priority FLOAT       NOT NULL,
    status            TEXT        NOT NULL DEFAULT 'PENDING',
    submitter         TEXT        NOT NULL,
    session_id        UUID        NOT NULL,
    deadline          TIMESTAMPTZ,
    dependencies      UUID[]      NOT NULL DEFAULT '{}',
    task_graph_id     UUID,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON goals (session_id, status);
CREATE INDEX ON goals (computed_priority DESC) WHERE status = 'PENDING';

-- Goal conflicts
CREATE TABLE goal_conflicts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_a_id       UUID REFERENCES goals(id),
    goal_b_id       UUID REFERENCES goals(id),
    conflict_type   TEXT        NOT NULL,
    description     TEXT        NOT NULL,
    detected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

-- Task graphs
CREATE TABLE task_graphs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_id         UUID REFERENCES goals(id),
    graph_json      JSONB       NOT NULL,   -- full TaskGraph serialized
    critical_path   TEXT[]      NOT NULL,
    estimated_total_minutes INTEGER NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Task status tracking
CREATE TABLE task_status (
    task_id         TEXT        NOT NULL,
    goal_id         UUID REFERENCES goals(id),
    status          TEXT        NOT NULL DEFAULT 'PENDING',
    retry_count     INTEGER     NOT NULL DEFAULT 0,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    error_message   TEXT,
    PRIMARY KEY (task_id, goal_id)
);

-- Reasoning traces
CREATE TABLE reasoning_traces (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         TEXT        NOT NULL,
    goal_id         UUID,
    strategy        TEXT        NOT NULL,
    steps_json      JSONB       NOT NULL,
    conclusion      TEXT,
    confidence      FLOAT,
    cost_usd        FLOAT,
    duration_ms     INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON reasoning_traces (task_id);
CREATE INDEX ON reasoning_traces (goal_id);
```

### New API endpoints (Phase 2)

```
POST /goals/submit              Submit a new goal
GET  /goals                     List all goals for session
GET  /goals/{id}                Get single goal detail
GET  /goals/{id}/status         Goal + task graph + execution progress
GET  /goals/{id}/trace          All reasoning traces for this goal
POST /goals/{id}/resolve        Resolve a conflicted goal (operator action)
POST /goals/{id}/cancel         Cancel a goal

GET  /plan/{goal_id}            Get TaskGraph as JSON
GET  /plan/{goal_id}/mermaid    Get TaskGraph as Mermaid diagram syntax

GET  /schedule/{goal_id}        Get ExecutionSchedule
GET  /reasoning/{task_id}       Get ReasoningTrace for a task
```

---

## 8. Technology Stack Additions

| Component                 | Purpose                                          | Why added in Phase 2                               |
| ------------------------- | ------------------------------------------------ | -------------------------------------------------- |
| **NetworkX**              | DAG construction, cycle detection, critical path | Task dependency graph operations                   |
| **LangChain (core only)** | Prompt template management                       | Structured CoT / ToT / ReAct templates             |
| **Pydantic v2**           | Strict schema validation for LLM JSON output     | Decomposer parses LLM output into typed models     |
| **APScheduler**           | Deadline-based goal triggering                   | Cron-style goal scheduling (used fully in Phase 5) |
| **PyYAML**                | Load identity + principles from config files     | Runtime config without code changes                |

```toml
# Add to pyproject.toml
networkx = "^3.3"
langchain-core = "^0.3"
apscheduler = "^3.10"
pyyaml = "^6.0"
```

---

## 9. Prompt Templates

### Chain-of-Thought template (`prompts/reasoning/cot.yaml`)

```yaml
system: |
  {identity_block}
  You are in reasoning mode. Think step by step before answering.
  Format each step as: "Step N: [your reasoning]"
  End with: "Conclusion: [your final answer]"
  Do not skip steps. Show all reasoning.

user: |
  Question: {question}

  Context:
  {context}

  Think step by step. Maximum {max_steps} steps.
```

### Tree-of-Thought template (`prompts/reasoning/tot.yaml`)

```yaml
system: |
  {identity_block}
  You are in exploratory reasoning mode. Generate multiple approaches,
  score each, and select the best one.

user: |
  Problem: {question}

  Context: {context}

  Generate exactly 3 different approaches to solve this.
  For each approach:
    - Describe the approach in 2–3 sentences
    - Score it 0.0–1.0 (0=poor, 1=excellent)
    - Explain the score

  Then select the highest-scoring approach and explain why.
  Output as JSON: {"approaches": [...], "selected": N, "reasoning": "..."}
```

### ReAct template (`prompts/reasoning/react.yaml`)

```yaml
system: |
  {identity_block}
  You solve problems by alternating between thinking and acting.
  Format:
    Thought: [your reasoning about what to do next]
    Action: [tool_name({args})]  OR  [FINAL ANSWER: your conclusion]
    Observation: [result of action — filled in by system]

user: |
  Task: {question}
  Available tools: {available_tools}
  Context: {context}

  Begin. Maximum {max_steps} thought/action loops.
```

### Task decomposition template (`prompts/planning/decompose.yaml`)

```yaml
system: |
  {identity_block}
  You are a task planning system. Break complex goals into atomic,
  executable tasks that can each be completed in under 30 minutes.

user: |
  Goal: {goal_description}

  Available tools: {available_tools}
  Session context: {context}

  Rules:
  - Each task must have a single clear responsibility
  - Each task must be completable in < 30 minutes
  - Tasks must only reference tools from the available tools list
  - Identify all dependencies between tasks

  Output ONLY valid JSON matching this schema exactly. No preamble.

  Schema:
  {task_graph_schema}
```

---

## 10. Cognitive Demo

At the end of Week 7, this demo must run end-to-end successfully.

### Demo goal

```
POST /goals/submit
{
  "description": "Build a REST API for stock analysis with endpoints for price history and moving averages",
  "priority": 8,
  "deadline": null,
  "submitter": "user_demo"
}
```

### Expected system behavior

```
1. GoalManager receives goal, computes priority, persists to DB
   goal_id: goal_abc123, status: PENDING → ACTIVE

2. ReasoningEngine (CoT): "What does this goal require?"
   Step 1: Identify required API endpoints
   Step 2: Identify data sources for stock prices
   Step 3: Identify tech stack
   Conclusion: Need 5 tasks, requires web search + coding tools

3. TaskDecomposer produces TaskGraph:
   task_001: Research stock data APIs (tool: web_search, 10 min)
   task_002: Design API schema (tool: file_write, 15 min)
   task_003: Implement service (tool: bash, file_write, 25 min) ← depends on 001, 002
   task_004: Write tests (tool: bash, 20 min) ← depends on 003
   task_005: Write README (tool: file_write, 10 min) ← depends on 003

4. DependencyResolver validates:
   No cycles detected
   Critical path: task_001 → task_002 → task_003 → task_004 (65 min)

5. TaskScheduler produces ExecutionSchedule:
   Batch 0: [task_001, task_002]  ← parallel (no dependencies)
   Batch 1: [task_003]            ← depends on both
   Batch 2: [task_004, task_005]  ← parallel (depend on task_003)

6. TaskReady events emitted for batch 0 tasks
   (Phase 3 will consume these; Phase 2 stubs single execution)
```

### Expected API responses

```json
GET /goals/goal_abc123/status
{
  "goal": {
    "id": "goal_abc123",
    "description": "Build a REST API for stock analysis...",
    "status": "ACTIVE",
    "computed_priority": 8.0
  },
  "task_graph": {
    "total_tasks": 5,
    "tasks_pending": 5,
    "tasks_active": 0,
    "tasks_completed": 0,
    "critical_path": ["task_001", "task_002", "task_003", "task_004"],
    "estimated_completion_minutes": 65
  },
  "schedule": {
    "batches": [
      ["task_001", "task_002"],
      ["task_003"],
      ["task_004", "task_005"]
    ]
  }
}
```

```
GET /plan/goal_abc123/mermaid

graph TD
    task_001["Research stock APIs<br/>10 min"] --> task_003
    task_002["Design API schema<br/>15 min"] --> task_003
    task_003["Implement service<br/>25 min"] --> task_004
    task_003 --> task_005
    task_004["Write tests<br/>20 min"]
    task_005["Write README<br/>10 min"]

    style task_001 fill:#EAF3DE
    style task_002 fill:#EAF3DE
    style task_003 fill:#FAEEDA
    style task_004 fill:#E6F1FB
    style task_005 fill:#E6F1FB
```

### Phase 2 capability matrix

| Capability                                     | Status     | Notes                                        |
| ---------------------------------------------- | ---------- | -------------------------------------------- |
| Maintain stable identity across model calls    | ✅ Yes     | Identity block injected into every call      |
| Enforce principles before acting               | ✅ Yes     | `PrinciplesEngine` wired into `ToolExecutor` |
| Reason using CoT / ToT / ReAct                 | ✅ Yes     | All 3 strategies implemented                 |
| Accept and queue complex goals                 | ✅ Yes     | `GoalManager` with priority queue            |
| Detect conflicting goals                       | ✅ Yes     | `ConflictDetector` with LLM classification   |
| Decompose goals into task DAGs                 | ✅ Yes     | `TaskDecomposer` + `DependencyResolver`      |
| Schedule tasks with parallel batching          | ✅ Yes     | `TaskScheduler` with level-order traversal   |
| Execute tasks in parallel with multiple agents | ⏳ Phase 3 | Agent orchestration in Phase 3               |
| Persist goals/plans across process restarts    | ✅ Yes     | Postgres persistence for all models          |
| Visualize task dependency graph                | ✅ Yes     | Mermaid endpoint                             |

---

## 11. Risk Register

| Risk                              | Level     | Description                                                                 | Mitigation                                                                                                                     |
| --------------------------------- | --------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| LLM JSON output unparseable       | 🔴 High   | Model does not always output valid JSON even when instructed                | Add retry with explicit error feedback to model. Validate with Pydantic and re-prompt on failure. Cap at 3 retries.            |
| ToT branch explosion              | 🟡 Medium | Tree-of-Thought generates too many branches, costs spike                    | Hard cap at 3 branches, depth 3. Score and prune aggressively at each level. Use `FAST` model for scoring.                     |
| Goal priority starvation          | 🟡 Medium | Low-priority goals never become active if high-priority goals keep arriving | Age boost in priority formula. Cap age boost at 1.5×. Alert if any goal is pending > 24h.                                      |
| Circular dependency not caught    | 🟡 Medium | Decomposer produces cyclical task graph that breaks scheduler               | NetworkX `find_cycle()` runs before any graph is persisted. Reject and re-decompose with error feedback.                       |
| Principles engine false positives | 🟡 Medium | Warn-level principles log too aggressively and fill logs                    | Tune `check_fn` thresholds. Warn-level violations use DEBUG log level by default.                                              |
| CoT trace memory bloat            | 🟢 Low    | Long reasoning chains consume large working memory per session              | Limit working memory per trace to 500KB. Compress old steps into summary after 10 steps.                                       |
| Conflict detection latency        | 🟢 Low    | LLM-based conflict detection adds 500ms to goal submission path             | Run conflict detection async — don't block `/goals/submit` response. Return goal ID immediately, flag conflict asynchronously. |

---

## 12. Definition of Done

Phase 2 is complete when **all eight** conditions below are true:

- [ ] All 14 acceptance criteria pass in CI (`pytest -m acceptance -k phase2`)
- [ ] Cognitive demo: goal → reasoning trace → task graph → schedule all visible via API
- [ ] Identity block appears in every model call log (automated check in CI)
- [ ] Blocking principle violation never reaches `ToolExecutor` (integration test)
- [ ] LLM JSON output parsing succeeds on first attempt ≥ 90% of the time (eval over 50 runs)
- [ ] Task graphs with circular dependencies are rejected with a clear error, not a crash
- [ ] All reasoning traces queryable by `task_id` within 100ms (performance test)
- [ ] Test coverage ≥ 80% across all Phase 2 modules (`cognitive/`, `planning/`)

> When all eight conditions above are true, Phase 2 is complete and **Phase 3: Agent Orchestration** can begin.

---

_Cognitive AI OS — Phase 2 Cognitive Brain · Detailed implementation plan_
