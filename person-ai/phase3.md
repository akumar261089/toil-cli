# Phase 3: Agent Orchestration — Detailed Implementation Plan

> **Cognitive AI OS** · Weeks 8–11 · 5 Features · 30 Tasks · 16 Acceptance Tests

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Phase 2 Must Have Delivered](#2-what-phase-2-must-have-delivered)
3. [Build Order](#3-build-order)
4. [Repository Changes](#4-repository-changes)
5. [Week-by-Week Plan](#5-week-by-week-plan)
   - [Week 8 — Agent base, registry, manager](#week-8--agent-base-registry-manager)
   - [Week 9 — LangGraph state machines](#week-9--langgraph-state-machines)
   - [Week 10 — Collaboration engine + skill system](#week-10--collaboration-engine--skill-system)
   - [Week 11 — Agent monitor + integration + multi-agent demo](#week-11--agent-monitor--integration--multi-agent-demo)
6. [Feature Specifications](#6-feature-specifications)
   - [F3.1 Agent manager + registry](#f31-agent-manager--registry)
   - [F3.2 LangGraph state machine orchestration](#f32-langgraph-state-machine-orchestration)
   - [F3.3 Agent collaboration engine](#f33-agent-collaboration-engine)
   - [F3.4 Skill system — registry, invoker, composer](#f34-skill-system--registry-invoker-composer)
   - [F3.5 Agent monitor + heartbeat](#f35-agent-monitor--heartbeat)
7. [Agent Specifications](#7-agent-specifications)
   - [ResearchAgent](#researchagent)
   - [CodingAgent](#codingagent)
   - [PlanningAgent](#planningagent)
   - [TestingAgent](#testingagent)
   - [DataAgent](#dataagent)
8. [LangGraph Workflow Diagrams](#8-langgraph-workflow-diagrams)
9. [Skill Catalog (Phase 3 built-ins)](#9-skill-catalog-phase-3-built-ins)
10. [Data Models & Schemas](#10-data-models--schemas)
11. [Technology Stack Additions](#11-technology-stack-additions)
12. [Multi-Agent Demo](#12-multi-agent-demo)
13. [Risk Register](#13-risk-register)
14. [Definition of Done](#14-definition-of-done)

---

## 1. Executive Summary

Phase 3 transforms the system from a **single-threaded planner** into a **parallel autonomous team**. Where Phase 2 built the ability to decompose goals into task graphs and schedule them, Phase 3 builds the agents that actually execute those tasks — concurrently, collaboratively, and with full lifecycle management.

At the end of Week 11, the system can:

- Spawn specialized agents (Research, Coding, Planning, Testing, Data) on demand
- Run multiple agents simultaneously on independent tasks from the same goal
- Coordinate agents via a typed message bus with shared artifact storage
- Execute agent workflows as inspectable, resumable LangGraph state machines
- Invoke pre-built skills as reusable reasoning workflows
- Detect and recover from stuck agents, infinite loops, and budget overruns

**The system becomes an autonomous research team — not just a planner.**

```
Phase 2 was:  receive goal → decompose → schedule → emit TaskReady events (one agent)
Phase 3 is:   TaskReady events → spawn agents → parallel execution → collaborate → synthesize
```

### What changes from Phase 2

| Dimension     | Phase 2                                          | Phase 3                                                 |
| ------------- | ------------------------------------------------ | ------------------------------------------------------- |
| Execution     | Single stub agent                                | 5 specialized agent types                               |
| Parallelism   | Sequential (batch prepared but not parallelized) | True concurrent execution via `asyncio.TaskGroup`       |
| Workflow      | Direct tool calls                                | LangGraph state machines (checkpointed)                 |
| Coordination  | None                                             | Typed message bus + shared workspace                    |
| Reuse         | Raw model calls                                  | Skill system (versioned, cached, composable)            |
| Observability | Basic logs                                       | Heartbeat monitoring + loop detection + budget tracking |

---

## 2. What Phase 2 Must Have Delivered

Before starting Phase 3, verify all Phase 2 acceptance criteria pass:

| Module              | Required capability                                                     |
| ------------------- | ----------------------------------------------------------------------- |
| `identity_engine`   | Identity block injected into every model call; immutable at runtime     |
| `principles_engine` | Blocking principles halt execution before `ToolExecutor`                |
| `reasoning_engine`  | CoT, ToT, ReAct all functional; traces persisted and queryable          |
| `goal_manager`      | Goals queued, prioritized, conflict-detected; only one ACTIVE at a time |
| `task_decomposer`   | Goals decompose into valid DAGs; cycles detected and rejected           |
| `task_scheduler`    | Batches computed correctly; `TaskReady` events emitted in order         |

> **Do not start Phase 3 if any Phase 2 acceptance test is failing.**

---

## 3. Build Order

```
1. AgentBase + agent types (stubs)   ← defines the interface all agents implement
         ↓
2. AgentRegistry                     ← catalog of agent capabilities, required before manager
         ↓
3. AgentManager                      ← spawns/terminates agents, depends on registry
         ↓
4. LangGraph workflows               ← replaces stub run() with real state machines
         ↓
5. AgentBus + SharedWorkspace        ← inter-agent communication and artifact sharing
         ↓
6. Skill system                      ← reusable workflows agents can invoke
         ↓
7. AgentMonitor                      ← last: monitoring wraps the running system
```

---

## 4. Repository Changes

```
ai_os/
├── core/                            # Phase 1 (unchanged)
├── cognitive/                       # Phase 2 (unchanged)
├── planning/                        # Phase 2 (unchanged)
│
├── agents/                          # NEW in Phase 3
│   ├── base.py                      # AgentBase ABC
│   ├── registry.py                  # AgentRegistry + AgentSpec
│   ├── manager.py                   # AgentManager: spawn, terminate, list
│   ├── lifecycle.py                 # LifecycleController: init, pause, resume, checkpoint
│   ├── monitor.py                   # AgentMonitor: heartbeat, loop detection, budget
│   ├── types/
│   │   ├── research_agent.py        # ResearchAgent
│   │   ├── coding_agent.py          # CodingAgent
│   │   ├── planning_agent.py        # PlanningAgent
│   │   ├── testing_agent.py         # TestingAgent
│   │   └── data_agent.py           # DataAgent
│   └── workflows/                   # LangGraph state machines
│       ├── research_workflow.py
│       ├── coding_workflow.py
│       ├── planning_workflow.py
│       ├── testing_workflow.py
│       └── data_workflow.py
│
├── collaboration/                   # NEW in Phase 3
│   ├── bus.py                       # AgentBus: asyncio pub/sub
│   ├── workspace.py                 # SharedWorkspace: Redis namespace
│   ├── messages.py                  # AgentMessage types
│   └── conflict_resolver.py        # First-writer-wins + notify
│
├── skills/                          # NEW in Phase 3
│   ├── registry.py                  # SkillRegistry: load, get, list
│   ├── invoker.py                   # SkillInvoker: execute skill steps
│   ├── composer.py                  # SkillComposer: nested skill resolution
│   ├── evaluator.py                 # SkillEvaluator: quality scoring
│   ├── cache.py                     # Input-hash-based result caching
│   └── catalog/                     # Built-in skill YAML definitions
│       ├── analyze_code.yaml
│       ├── summarize_document.yaml
│       ├── generate_tests.yaml
│       ├── debug_error.yaml
│       ├── research_topic.yaml
│       └── generate_plan.yaml
│
├── prompts/                         # EXTENDED in Phase 3
│   └── agents/
│       ├── research_agent.yaml
│       ├── coding_agent.yaml
│       ├── planning_agent.yaml
│       ├── testing_agent.yaml
│       └── data_agent.yaml
│
└── tests/
    ├── test_agent_manager.py        # NEW
    ├── test_langgraph_workflows.py  # NEW
    ├── test_collaboration.py        # NEW
    ├── test_skill_system.py         # NEW
    └── test_agent_monitor.py       # NEW
```

---

## 5. Week-by-Week Plan

### Week 8 — Agent base, registry, manager

> Days 36–40. Define what an agent is, catalog agent types, and build the spawning infrastructure.

#### Day 36: AgentBase ABC + data models

1. Define `AgentBase` ABC with methods: `run(task)`, `report_progress()`, `yield_result()`, `self_terminate()`
2. Define `AgentHandle`: `id (UUID)`, `type`, `status`, `assigned_task_id`, `spawned_at`, `session_id`
3. Define `AgentStatus` enum: `SPAWNING | RUNNING | PAUSED | COMPLETED | FAILED | TERMINATED`
4. Define `AgentSpec`: `type`, `capabilities: list[str]`, `tool_requirements: list[str]`, `model_preference: TaskType`, `max_concurrent_tasks: int`
5. Write unit tests: `AgentBase` raises `NotImplementedError` for all abstract methods

#### Day 37: AgentRegistry

1. Implement `AgentRegistry.register(spec: AgentSpec) → None`
2. Implement `AgentRegistry.match_to_task(task: Task) → AgentSpec`: score each registered spec against task's `tool_hints` and `agent_type` field
3. Implement `AgentRegistry.get(agent_type: str) → AgentSpec`
4. Implement `AgentRegistry.list() → list[AgentSpec]`
5. Pre-register all 5 built-in agent specs at startup (loaded from `config/agents.yaml`)
6. Write unit tests: registry returns correct agent type for 10 predefined task descriptions

#### Days 38–39: AgentManager

1. Implement `AgentManager.spawn(request: SpawnRequest) → AgentHandle`
   - Check `active_count < MAX_AGENTS_PER_SESSION` (default 5) — raise `AgentLimitExceeded` if at limit
   - Instantiate agent class by type
   - Allocate isolated memory namespace: `agent:{session_id}:{agent_id}:`
   - Allocate tool scope from `SpawnRequest.tool_scope`
   - Start `asyncio.Task` for agent's `run()` coroutine
   - Register handle in Redis: `agent:{agent_id}` → `AgentHandle` JSON
2. Implement `AgentManager.terminate(agent_id)`: cancel asyncio task → update status → cleanup namespace
3. Implement `AgentManager.get(agent_id) → AgentHandle`
4. Implement `AgentManager.list_active(session_id) → list[AgentHandle]`
5. Write integration tests: concurrent spawn of 5 agents; 6th raises `AgentLimitExceeded`

#### Day 40: LifecycleController

1. Implement `LifecycleController.pause(agent_id)`: emit `PAUSE` signal to agent's asyncio queue
2. Implement `LifecycleController.resume(agent_id)`: emit `RESUME` signal
3. Implement `LifecycleController.checkpoint(agent_id)`: serialize current `AgentState` to Redis
4. Implement `LifecycleController.restore(agent_id)`: deserialize state from Redis → rebuild asyncio context
5. Wire checkpoint into LangGraph `MemorySaver` (stub for now, wired in Day 44)
6. Expose `POST /agents/{id}/pause`, `POST /agents/{id}/resume`, `GET /agents/{id}/state`

---

### Week 9 — LangGraph state machines

> Days 41–45. Replace stub `run()` implementations with real LangGraph workflows — checkpointed, inspectable, resumable.

#### Day 41: LangGraph foundation + AgentState

1. Install and configure `langgraph` + `langchain-core`
2. Define `AgentState` TypedDict (shared across all agent types):
   ```python
   class AgentState(TypedDict):
       task: Task
       steps: list[dict]
       tool_results: list[ToolResult]
       reasoning_trace: ReasoningTrace | None
       status: str
       error: str | None
       result: str | None
       cost_usd: float
       retry_count: int
   ```
3. Wire `LangGraph MemorySaver` with Redis backend — checkpoints keyed by `{agent_id}:{step}`
4. Write unit test: state serializes and deserializes correctly round-trip through Redis

#### Days 42–43: ResearchAgent + CodingAgent workflows

**ResearchAgent workflow (Day 42):**

```
plan_research → execute_searches → synthesize_findings → validate_output → report_result
                     ↓ (if search fails)
                handle_error → retry OR escalate
```

1. `plan_research` node: CoT reasoning to identify search queries from task description
2. `execute_searches` node: call `WebSearchTool` for each query via `ToolExecutor`
3. `synthesize_findings` node: call reasoning engine to synthesize search results into structured output
4. `validate_output` node: check output matches task's `output_schema`
5. `handle_error` node: classify error → retry (max 2) or escalate to `GoalManager`
6. `report_result` node: write result to `SharedWorkspace` + emit `RESULT_READY` on `AgentBus`
7. Conditional edges: `validate_output` → `report_result` (pass) OR `handle_error` (fail)

**CodingAgent workflow (Day 43):**

```
understand_task → research_codebase → write_code → run_tests
                                          ↑               ↓ (if tests fail, max 3x)
                                    fix_code ←───────── analyze_failure
                                          ↓ (tests pass)
                                      commit → report_result
```

1. `understand_task` node: ReAct reasoning to clarify requirements and approach
2. `research_codebase` node: `FileTool` tree + read relevant files
3. `write_code` node: generate code using `CODING` task type in model router
4. `run_tests` node: `BashTool` runs test suite, captures structured `TestResult`
5. `analyze_failure` node: read `TestResult.errors` → reason about fix → produce patch
6. `fix_code` node: apply patch using `FileTool.write`
7. `commit` node: `BashTool` git add + commit (stub; full git tool in Phase 4)
8. Conditional edge: `run_tests` → `commit` (exit_code=0) OR `analyze_failure` (exit_code≠0, retry≤3) OR `handle_error` (retry>3)

#### Days 44–45: PlanningAgent + TestingAgent + DataAgent

**PlanningAgent (Day 44):**

```
analyze_goal → research_context → generate_strategy → evaluate_strategy → produce_plan → report_result
                                        ↓ (if score < 0.7)
                                  refine_strategy (max 2x)
```

**TestingAgent (Day 44):**

```
read_codebase → generate_test_cases → write_tests → run_tests → analyze_coverage → report_result
```

**DataAgent (Day 45):**

```
understand_schema → fetch_data → clean_data → transform_data → validate_output → report_result
```

- Wire `LangGraph MemorySaver` into all workflows using Redis checkpoint backend
- Add `GET /agents/{id}/graph` endpoint returning LangGraph graph as Mermaid/DOT format
- Write integration tests: each agent workflow runs end-to-end on a sample task; killed agent resumes from checkpoint

---

### Week 10 — Collaboration engine + skill system

> Days 46–50. Enable agents to talk to each other and build the skill library.

#### Days 46–47: AgentBus + SharedWorkspace

1. Define `AgentMessage` dataclass: `id`, `from_agent_id`, `to_agent_id | broadcast`, `type: MessageType`, `payload`, `ttl_seconds`, `created_at`
2. Define `MessageType` enum: `RESULT_READY | REQUEST_ARTIFACT | CONFLICT_REPORT | STATUS_UPDATE | BROADCAST`
3. Implement `AgentBus` using asyncio pub/sub:
   - `publish(message: AgentMessage) → None`
   - `subscribe(agent_id, callback) → None`
   - `unsubscribe(agent_id) → None`
   - Broadcast topic: all agents receive; direct topic: only named recipient
   - TTL enforcement: drop messages older than `ttl_seconds` on delivery
4. Implement `SharedWorkspace` backed by Redis namespace `agents:{session_id}:shared:`:
   - `write(key, value, agent_id) → WriteResult`: first-writer-wins, returns `{success, existing_owner}`
   - `read(key) → value | None`
   - `list_keys(prefix) → list[str]`
5. Implement `ConflictResolver`: if `write()` detects collision → emit `CONFLICT_REPORT` on bus → notify losing agent
6. Write tests: message delivery < 100ms; TTL drop works; write collision triggers conflict report

#### Days 48–50: Skill system

**Day 48 — Skill data model + registry:**

1. Define `SkillSpec` dataclass loaded from YAML: `name`, `version`, `description`, `inputs: dict`, `outputs: dict`, `steps: list[SkillStep]`, `tags: list[str]`
2. Define `SkillStep` union type: `ModelCallStep | ToolCallStep | SkillCallStep`
3. Define `SkillResult`: `outputs: dict`, `steps_taken: int`, `cost_usd: float`, `duration_ms: int`, `cached: bool`
4. Implement `SkillRegistry.load_from_dir(path) → None`: scan `skills/catalog/*.yaml`, parse, register
5. Implement `SkillRegistry.get(name, version="latest") → SkillSpec`
6. Implement `SkillRegistry.list(tags=None) → list[SkillSpec]`
7. Write all 6 built-in skill YAML files (see Section 9)

**Day 49 — SkillInvoker + SkillComposer:**

1. Implement `SkillInvoker.execute(spec, inputs) → SkillResult`:
   - For each `ModelCallStep`: call model router with rendered template
   - For each `ToolCallStep`: call tool executor with resolved args
   - For each `SkillCallStep`: recursively call `SkillComposer.resolve()`
2. Implement `SkillComposer.resolve(skill_call_step, inputs) → SkillResult`:
   - Resolve nested skill by name + version from registry
   - Detect circular references: maintain call stack, raise `SkillCircularDependencyError` if seen twice
   - Execute resolved skill via `SkillInvoker`
3. Write unit tests: nested skill call resolves correctly; circular reference raises error; not infinite loop

**Day 50 — Skill cache + evaluator:**

1. Implement `SkillCache`:
   - `get(skill_name, input_hash) → SkillResult | None`: check Redis key `skill:{name}:{hash}`
   - `set(skill_name, input_hash, result, ttl=3600) → None`
   - `input_hash = sha256(json.dumps(inputs, sort_keys=True))`
2. Implement `SkillEvaluator.score(skill_name, result, expected_schema) → float`:
   - Check output matches expected schema (0 or 1 for schema match)
   - Check result completeness via LLM judge (0.0–1.0)
   - Return weighted average
3. Wire cache into `SkillInvoker`: check cache before execution; write cache after execution
4. Write tests: identical inputs return cached result; different inputs miss cache; TTL expiry works

---

### Week 11 — Agent monitor + integration + multi-agent demo

> Days 51–55. Monitoring, end-to-end wiring, and the Phase 3 multi-agent demo.

#### Days 51–52: AgentMonitor

1. Define `MonitorAlert` dataclass: `type: AlertType`, `agent_id`, `session_id`, `details`, `recommended_action`, `created_at`
2. Define `AlertType` enum: `STUCK | LOOP | BUDGET | CRASH`
3. Implement heartbeat registry: Redis hash `{session_id}:heartbeats` → `{agent_id: last_seen_ts}`
4. Patch `AgentBase.run()`: emit heartbeat to Redis every 10s via background task
5. Implement `AgentMonitor` as a background `asyncio.Task`:
   - Poll heartbeat registry every 15s
   - **Stuck detection**: `now() - last_seen_ts > 30s` → emit `STUCK` alert
   - **Loop detection**: per-agent sliding window of last 10 `(tool_name, args_hash)` pairs → if same pair seen ≥ 3 times → emit `LOOP` alert
   - **Budget detection**: check `CostLedger.session_total(session_id)` every 60s → emit `BUDGET` alert at 80%; hard stop at 100%
6. Implement alert dispatcher: write to structured log + optionally POST to `ALERT_WEBHOOK_URL` env var
7. Expose `GET /monitor/alerts?session_id=&type=` endpoint

#### Days 53–54: End-to-end multi-agent integration

1. Wire full pipeline from Phase 2 `TaskReady` events → `AgentManager.spawn()` → agent workflows
2. Connect `TaskScheduler` batches to `AgentManager`: when batch N is emitted, spawn one agent per task (up to `MAX_AGENTS_PER_SESSION`)
3. Connect agent `RESULT_READY` bus messages to `TaskStatusTracker.update(task_id, COMPLETED)`
4. Connect `TaskStatusTracker` status changes to `TaskScheduler` reschedule
5. Add `GET /session/{id}/agents` endpoint: all active agents + status for a session
6. Integration test: submit goal → decompose → schedule → spawn 2 agents → both complete → results in shared workspace

#### Day 55: Multi-agent demo + acceptance tests

1. Run Phase 3 acceptance demo (see Section 12)
2. Run all 16 acceptance tests (`pytest -m acceptance -k phase3`)
3. Concurrency test: 5 agents running simultaneously on a single goal's task graph
4. Checkpoint/resume test: kill agent mid-workflow → restart → resumes from last checkpoint
5. Skill cache test: identical `analyze_code` invocations return cached result on second call
6. Monitor test: heartbeat absence for 35s triggers stuck alert for correct agent

---

## 6. Feature Specifications

---

### F3.1 Agent manager + registry

> **Tag:** Orchestration · **Week:** 8, Days 36–39

#### Purpose

Dynamic spawning, routing, and teardown of specialized agents. The registry is the source of truth for what agent types exist, what they can do, and which tasks they are suited for. The manager is the only code path that creates agent instances.

#### Inputs

```python
SpawnRequest {
    agent_type: str             # ResearchAgent | CodingAgent | etc.
    task_id: str
    task: Task                  # the full Task object from TaskGraph
    tool_scope: list[str]       # permission scopes to grant this agent
    session_id: str
    context: dict               # relevant memory, goal description, prior results
}
```

#### Outputs

```python
AgentHandle {
    id: UUID
    type: str
    status: AgentStatus
    assigned_task_id: str
    spawned_at: datetime
    session_id: str
    memory_namespace: str       # e.g. "agent:sess_abc:agent_xyz:"
    tool_scope: list[str]
}
```

#### AgentSpec (registered in `config/agents.yaml`)

```yaml
agents:
  - type: ResearchAgent
    capabilities: [web_search, text_synthesis, fact_checking]
    tool_requirements: [WEB_SEARCH, HTTP_GET]
    model_preference: FAST
    max_concurrent_tasks: 3

  - type: CodingAgent
    capabilities: [code_writing, code_review, debugging, test_writing]
    tool_requirements: [BASH_EXEC, FILESYSTEM_READ, FILESYSTEM_WRITE]
    model_preference: CODING
    max_concurrent_tasks: 1

  - type: PlanningAgent
    capabilities: [goal_decomposition, strategy_generation, timeline_estimation]
    tool_requirements: [WEB_SEARCH]
    model_preference: REASONING
    max_concurrent_tasks: 2

  - type: TestingAgent
    capabilities: [test_generation, test_execution, coverage_analysis]
    tool_requirements: [BASH_EXEC, FILESYSTEM_READ, FILESYSTEM_WRITE]
    model_preference: CODING
    max_concurrent_tasks: 1

  - type: DataAgent
    capabilities:
      [data_fetching, data_cleaning, data_transformation, schema_analysis]
    tool_requirements: [HTTP_GET, FILESYSTEM_READ, FILESYSTEM_WRITE]
    model_preference: REASONING
    max_concurrent_tasks: 2
```

#### Task-to-Agent Matching Algorithm

```python
def match_to_task(task: Task, registry: AgentRegistry) -> AgentSpec:
    """
    Score each registered agent type against the task.
    Score = (capability_overlap / task_hints) + (0.5 if agent_type matches task.agent_type)
    """
    if task.agent_type in registry:
        return registry.get(task.agent_type)  # direct match from decomposer hint

    # Fallback: score by capability overlap with task tool_hints
    scores = {}
    for spec in registry.list():
        overlap = len(set(spec.capabilities) & set(task.tool_hints))
        scores[spec.type] = overlap / max(len(task.tool_hints), 1)

    return registry.get(max(scores, key=scores.get))
```

#### Contracts & Invariants

- Agent types: `ResearchAgent`, `CodingAgent`, `PlanningAgent`, `TestingAgent`, `DataAgent`
- Max concurrent agents per session: 5 (configurable via `MAX_AGENTS_PER_SESSION` env var)
- Each agent gets isolated memory namespace: `agent:{session_id}:{agent_id}:`
- Each agent gets isolated tool scope — cannot access tools outside its `SpawnRequest.tool_scope`
- Spawning when at limit raises `AgentLimitExceeded` with current active agent count
- `AgentManager.terminate()` cancels the asyncio task, checkpoints state, cleans namespace

#### Implementation Steps

1. Define `AgentBase` ABC: `run(task)`, `report_progress()`, `yield_result()`, `self_terminate()`
2. Define all 5 agent type classes extending `AgentBase` (stubs initially, wired in Week 9)
3. Implement `AgentRegistry`: load from `config/agents.yaml` at startup, provide match/get/list
4. Implement `AgentManager.spawn()`: validate limit → instantiate → allocate namespace → start asyncio.Task
5. Implement `AgentManager.terminate()`: cancel task → checkpoint → cleanup → update status
6. Implement `LifecycleController`: pause/resume signals + checkpoint/restore via LangGraph `MemorySaver`
7. Expose: `POST /agents/spawn`, `DELETE /agents/{id}`, `GET /agents/{id}`, `GET /session/{id}/agents`

#### Acceptance Criteria

- [ ] `ResearchAgent` and `CodingAgent` spawn and run concurrently on independent tasks
- [ ] Spawning 6 agents when session limit is 5 raises `AgentLimitExceeded` with count in message
- [ ] Registry returns correct agent type for 10 predefined task descriptions (unit test)
- [ ] Terminated agent's memory namespace is cleaned from Redis within 5s

---

### F3.2 LangGraph state machine orchestration

> **Tag:** Orchestration · **Week:** 9, Days 41–45

#### Purpose

Model every agent's execution as an **explicit state machine** using LangGraph `StateGraph`. Each node is a discrete reasoning or action step. Edges are conditional based on state values — never arbitrary code branches. Workflows are fully serializable: can be checkpointed mid-execution and resumed after crash.

#### Inputs

```python
# Each workflow is initialized with:
initial_state: AgentState = {
    "task": task,
    "steps": [],
    "tool_results": [],
    "reasoning_trace": None,
    "status": "running",
    "error": None,
    "result": None,
    "cost_usd": 0.0,
    "retry_count": 0
}
```

#### Outputs

```python
FinalState: AgentState  # with status = "completed" | "failed" | "escalated"

# And published to AgentBus:
AgentMessage(
    type=MessageType.RESULT_READY,
    payload={"task_id": ..., "result": ..., "cost_usd": ...}
)
```

#### Standard Node Catalog (shared across all agent workflows)

```
plan_step           Use reasoning engine (CoT/ReAct) to plan the next action
execute_tool        Call ToolExecutor with planned tool + args
validate_output     Check result matches task.output_schema
handle_error        Classify error type → decide retry or escalate
report_result       Write to SharedWorkspace + emit RESULT_READY on AgentBus
```

#### Conditional Edge Patterns

```python
# Pattern 1: Validation gate
graph.add_conditional_edges(
    "validate_output",
    lambda state: "report_result" if state["status"] == "valid" else "handle_error"
)

# Pattern 2: Retry with limit
graph.add_conditional_edges(
    "handle_error",
    lambda state: (
        "execute_tool" if state["retry_count"] < 2
        else "escalate"
    )
)

# Pattern 3: Test-fix loop (CodingAgent)
graph.add_conditional_edges(
    "run_tests",
    lambda state: (
        "commit" if state["tool_results"][-1].exit_code == 0
        else "analyze_failure" if state["retry_count"] < 3
        else "handle_error"
    )
)
```

#### Checkpoint Configuration

```python
from langgraph.checkpoint.redis import RedisSaver

checkpointer = RedisSaver(
    redis_url=settings.REDIS_URL,
    ttl=7200,           # 2 hour checkpoint TTL
)

graph = StateGraph(AgentState)
# ... add nodes and edges ...
compiled = graph.compile(checkpointer=checkpointer)

# Execute with thread_id for checkpoint isolation
config = {"configurable": {"thread_id": f"{agent_id}"}}
result = await compiled.ainvoke(initial_state, config=config)
```

#### Contracts & Invariants

- Every agent workflow is a `LangGraph StateGraph` with typed `AgentState` dict
- Nodes are pure functions: `(state: AgentState) → AgentState` — no side effects except via `ToolExecutor`
- Edges are conditional on `state` values only — no external state reads in edge functions
- Workflows are serializable — `MemorySaver` checkpoints after every node completion
- Killed process resumes from last checkpoint on restart (not from the beginning)
- `GET /agents/{id}/graph` returns the graph as Mermaid syntax for visualization

#### Implementation Steps

1. Define `AgentState` TypedDict with all required fields
2. Configure `RedisSaver` checkpointer with `REDIS_URL` from secrets vault
3. Implement `ResearchAgent` `StateGraph`: 6 nodes, conditional edges (Day 42)
4. Implement `CodingAgent` `StateGraph`: 8 nodes including test-fix loop (Day 43)
5. Implement `PlanningAgent`, `TestingAgent`, `DataAgent` `StateGraph`s (Day 44–45)
6. Wire `LifecycleController.checkpoint()` to `compiled.get_state(config)`
7. Wire `LifecycleController.restore()` to `compiled.ainvoke(None, config)` (resume from checkpoint)
8. Expose `GET /agents/{id}/graph` returning Mermaid representation of compiled graph

#### Acceptance Criteria

- [ ] `CodingAgent` graph has ≥ 5 nodes and correct edges for success and error paths
- [ ] Killed agent process (simulated `SIGKILL`) resumes from last checkpoint on restart
- [ ] Graph visualization endpoint returns valid Mermaid syntax parseable by mermaid.js
- [ ] Each node in the graph is a pure function: same input state always produces same output state

---

### F3.3 Agent collaboration engine

> **Tag:** Orchestration · **Week:** 10, Days 46–47

#### Purpose

Agents working on dependent tasks need to **share intermediate results, request artifacts from each other, and surface conflicts** without calling each other's code directly. This module defines the message-passing protocol and shared artifact storage between all agents in a session.

#### Message Types

```python
class MessageType(str, Enum):
    RESULT_READY     = "result_ready"     # agent finished, result available in SharedWorkspace
    REQUEST_ARTIFACT = "request_artifact" # agent requests a specific key from SharedWorkspace
    CONFLICT_REPORT  = "conflict_report"  # two agents tried to write the same key
    STATUS_UPDATE    = "status_update"    # agent reports progress (0–100%)
    BROADCAST        = "broadcast"        # message to all agents in session
```

#### AgentMessage Schema

```python
AgentMessage {
    id: UUID                            # unique message ID
    from_agent_id: str                  # sender
    to_agent_id: str | None             # None = broadcast to all
    type: MessageType
    payload: dict                       # message-type-specific content
    ttl_seconds: int                    # default 60; drop if not delivered within TTL
    created_at: datetime
    session_id: str
}
```

#### Message Payload Schemas

```python
# RESULT_READY
{
    "task_id": str,
    "workspace_key": str,        # where to find the result in SharedWorkspace
    "output_schema": dict,       # schema of the result for consumers
    "cost_usd": float
}

# REQUEST_ARTIFACT
{
    "workspace_key": str,        # key being requested
    "requester_task_id": str,
    "blocking": bool             # True = requesting agent should wait for this
}

# CONFLICT_REPORT
{
    "workspace_key": str,
    "winner_agent_id": str,
    "loser_agent_id": str,
    "resolution": "first_writer_wins"
}

# STATUS_UPDATE
{
    "task_id": str,
    "progress_pct": int,         # 0–100
    "current_step": str,
    "cost_so_far_usd": float
}
```

#### SharedWorkspace Key Convention

```
agents:{session_id}:shared:{task_id}:output       # task result
agents:{session_id}:shared:{task_id}:artifacts    # list of file paths written
agents:{session_id}:shared:{goal_id}:summary      # synthesized goal summary
agents:{session_id}:shared:context                # shared context for all agents
```

#### Contracts & Invariants

- Agents communicate via typed `AgentMessage` objects — never direct function calls between agents
- Shared artifacts live in `SharedWorkspace` (Redis), not in agent-private namespaces
- Conflict resolution: first-writer-wins + emit `CONFLICT_REPORT` to losing agent
- Broadcast messages have TTL of 60s — stale messages dropped on delivery
- `AgentBus` is session-scoped — agents in different sessions cannot communicate

#### Implementation Steps

1. Define `AgentMessage`, `MessageType`, payload schemas (Pydantic v2)
2. Implement `AgentBus` using `asyncio` pub/sub:
   - Internal dict: `{topic: list[asyncio.Queue]}` where topic = `agent_id` or `broadcast`
   - `publish()`: put message in recipient's queue + broadcast queue
   - `subscribe()`: register agent's queue for its topic
   - TTL enforcement: on delivery, check `now() - created_at > ttl_seconds` → drop
3. Implement `SharedWorkspace`:
   - `write(key, value, agent_id)`: `SET NX` in Redis → returns `{success: bool, owner: str}`
   - `read(key)`: `GET` from Redis
   - `list_keys(prefix)`: `SCAN` with prefix filter
4. Implement `ConflictResolver`: on `write()` collision → build `CONFLICT_REPORT` → `bus.publish()`
5. Patch agent workflows: `report_result` node writes to `SharedWorkspace` + publishes `RESULT_READY`
6. Patch agent workflows: `understand_task` node checks `SharedWorkspace` for dependency results

#### Acceptance Criteria

- [ ] `ResearchAgent` `RESULT_READY` message is received by `CodingAgent` within 100ms
- [ ] Two agents writing to the same `SharedWorkspace` key triggers `CONFLICT_REPORT`, not a data race
- [ ] Broadcast message older than 60s is not delivered to a late-joining agent
- [ ] Agent cannot read keys in another session's workspace namespace

---

### F3.4 Skill system — registry, invoker, composer

> **Tag:** Skills · **Week:** 10, Days 48–50

#### Purpose

Skills are **reusable, versioned, composable reasoning workflows** defined as YAML. They sit above raw tool calls but below full agent workflows. Rather than re-prompting from scratch for recurring operations like `analyze_code` or `summarize_document`, agents invoke skills that encapsulate the proven prompt + tool sequence, cached by input hash.

#### SkillSpec YAML Structure

```yaml
name: analyze_code
version: "1.0.0"
description: "Analyze a code file or snippet for quality, issues, and improvement suggestions"
tags: [coding, analysis, review]

inputs:
  code: string
  language: string
  focus:
    type: string
    enum: [quality, security, performance, all]
    default: all

outputs:
  issues: array
  suggestions: array
  overall_score: number # 0.0–1.0
  summary: string

steps:
  - type: model_call
    id: step_1
    model_task_type: CODING
    template: prompts/skills/analyze_code_step1.yaml
    inputs:
      code: "{{inputs.code}}"
      language: "{{inputs.language}}"
      focus: "{{inputs.focus}}"
    outputs_to: raw_analysis

  - type: model_call
    id: step_2
    model_task_type: FAST
    template: prompts/skills/analyze_code_step2.yaml
    inputs:
      raw_analysis: "{{step_1.raw_analysis}}"
    outputs_to: structured_output
    output_schema: "{{outputs}}"
```

#### Skill Composition Example

```yaml
name: review_and_fix
version: "1.0.0"
description: "Analyze code then generate fixes for found issues"

steps:
  - type: skill_call # calls another skill
    id: step_1
    skill: analyze_code
    version: "1.0.0"
    inputs:
      code: "{{inputs.code}}"
      language: "{{inputs.language}}"
    outputs_to: analysis

  - type: skill_call # calls another skill using first skill's output
    id: step_2
    skill: generate_fix
    version: "1.0.0"
    inputs:
      code: "{{inputs.code}}"
      issues: "{{step_1.analysis.issues}}"
    outputs_to: fixes
```

#### Cache Key Computation

```python
import hashlib, json

def compute_cache_key(skill_name: str, version: str, inputs: dict) -> str:
    canonical = json.dumps(inputs, sort_keys=True, default=str)
    hash_val = hashlib.sha256(canonical.encode()).hexdigest()[:16]
    return f"skill:{skill_name}:{version}:{hash_val}"
```

#### Contracts & Invariants

- Skills are defined as YAML specs: immutable at runtime, versioned, stored in `skills/catalog/`
- Skill steps are: `model_call | tool_call | skill_call` — no arbitrary Python in skill definitions
- Results cached by `(skill_name + version + input_hash)` with 1h TTL in Redis
- Callers can pin to a version: `SkillRegistry.get("analyze_code", version="1.0.0")`
- Circular skill composition (A calls B calls A) raises `SkillCircularDependencyError` — not infinite loop
- New skill YAML in `catalog/` is available via `SkillRegistry` within 100ms of file load

#### Implementation Steps

1. Define `SkillSpec`, `SkillStep`, `ModelCallStep`, `ToolCallStep`, `SkillCallStep`, `SkillResult` dataclasses
2. Implement `SkillRegistry.load_from_dir(path)`: parse all `*.yaml` in catalog, validate schema, register
3. Implement `SkillInvoker.execute(spec, inputs) → SkillResult`: iterate steps, resolve template vars, execute
4. Implement `SkillComposer.resolve(skill_call_step, inputs, call_stack) → SkillResult`:
   - Check `call_stack` for circular reference before recursing
   - Look up sub-skill in registry
   - Execute via `SkillInvoker`
5. Implement `SkillCache`: check Redis before execute; write Redis after execute
6. Implement `SkillEvaluator.score(result, expected_outputs)`: schema match + LLM judge
7. Expose: `GET /skills`, `GET /skills/{name}`, `POST /skills/invoke`

#### Acceptance Criteria

- [ ] `analyze_code` skill with identical inputs returns cached result on second call (no model call)
- [ ] Circular skill composition raises `SkillCircularDependencyError`, not an infinite loop
- [ ] New skill YAML loaded to `catalog/` is available via `SkillRegistry` within 100ms
- [ ] Skill invocation with invalid inputs raises `SkillValidationError` with field-level details

---

### F3.5 Agent monitor + heartbeat

> **Tag:** Orchestration · **Week:** 11, Days 51–52

#### Purpose

Continuous, automated visibility into every running agent. Detects three failure modes: **stuck agents** (no progress), **looping agents** (repeating the same tool call), and **budget overruns**. Triggers graduated responses from logging to hard stops.

#### Inputs (automatic — agents emit these)

```python
AgentHeartbeat {
    agent_id: str
    session_id: str
    status: AgentStatus
    current_node: str           # current LangGraph node name
    last_tool_called: str | None
    last_tool_args_hash: str | None
    cost_so_far_usd: float
    step_count: int
    timestamp: datetime
}
```

#### Outputs

```python
MonitorAlert {
    id: UUID
    type: AlertType             # STUCK | LOOP | BUDGET | CRASH
    agent_id: str
    session_id: str
    details: dict
    recommended_action: str
    severity: str               # warn | critical
    created_at: datetime
}
```

#### Detection Thresholds (configurable via env vars)

```
HEARTBEAT_INTERVAL_S    = 10     # agents emit heartbeat every N seconds
STUCK_THRESHOLD_S       = 30     # alert if no heartbeat for N seconds
LOOP_WINDOW_SIZE        = 10     # sliding window of last N tool calls
LOOP_REPEAT_THRESHOLD   = 3      # alert if same (tool, args_hash) seen N times in window
BUDGET_WARN_PCT         = 0.80   # warn at 80% of session budget
BUDGET_HARD_STOP_PCT    = 1.00   # hard stop at 100% of session budget
MONITOR_POLL_INTERVAL_S = 15     # how often monitor checks heartbeats
```

#### Alert Response Actions

```
STUCK (warn)     →  Log warning + notify operator webhook
STUCK (critical) →  Log error + trigger LifecycleController.checkpoint() + terminate agent
LOOP (warn)      →  Log warning + add "loop_detected" flag to AgentState
LOOP (critical)  →  Log error + inject "stop looping" instruction + if persists: terminate
BUDGET (warn)    →  Log warning + emit STATUS_UPDATE to agent with budget remaining
BUDGET (critical)→  Hard stop: LifecycleController.terminate() + surface BLOCKED to GoalManager
CRASH            →  Log error + attempt checkpoint restore + re-spawn if restore succeeds
```

#### Loop Detection Algorithm

```python
def detect_loop(agent_id: str, tool_call: tuple[str, str]) -> bool:
    """
    Maintain per-agent sliding window of (tool_name, args_hash) pairs.
    Returns True if same pair appears >= LOOP_REPEAT_THRESHOLD times.
    """
    window_key = f"monitor:loop_window:{agent_id}"
    window = redis.lrange(window_key, 0, LOOP_WINDOW_SIZE - 1)  # get last N calls

    # Count occurrences of this exact tool call in window
    count = sum(1 for entry in window if entry == f"{tool_call[0]}:{tool_call[1]}")

    # Append new call to front of window, trim to size
    redis.lpush(window_key, f"{tool_call[0]}:{tool_call[1]}")
    redis.ltrim(window_key, 0, LOOP_WINDOW_SIZE - 1)
    redis.expire(window_key, 3600)

    return count >= LOOP_REPEAT_THRESHOLD - 1  # -1 because we haven't pushed yet
```

#### Contracts & Invariants

- Agents emit heartbeat every 10s — implemented as background `asyncio.Task` in `AgentBase`
- `AgentMonitor` runs as a separate background `asyncio.Task` — never blocks agent execution
- Heartbeat absence for > 30s triggers `STUCK` alert for the correct agent (not all agents)
- Budget hard stop calls `LifecycleController.terminate()` and emits `BLOCKED` to `GoalManager`
- All alerts written to structured log + optionally POSTed to `ALERT_WEBHOOK_URL`
- Monitor alerts queryable via `GET /monitor/alerts?session_id=&type=&since=`

#### Implementation Steps

1. Define `AgentHeartbeat`, `MonitorAlert`, `AlertType` dataclasses
2. Patch `AgentBase.__init__()`: start background heartbeat task that writes to Redis every 10s
3. Implement `AgentMonitor.__init__()`: start background poll task
4. Implement `_check_stuck(session_id)`: scan heartbeat registry → find agents with `last_seen > 30s` ago
5. Implement `_check_loops(session_id)`: scan loop windows → find agents exceeding threshold
6. Implement `_check_budget(session_id)`: call `CostLedger.session_total()` → compare to limit
7. Implement `_dispatch_alert(alert)`: log + conditionally POST to webhook + store in Postgres `monitor_alerts`
8. Expose `GET /monitor/alerts` with filtering by `session_id`, `type`, `since`

#### Acceptance Criteria

- [ ] Heartbeat absence for 35s triggers `STUCK` alert for the correct agent (not others in same session)
- [ ] Identical tool call repeated 3 times triggers `LOOP` alert within one monitor poll cycle
- [ ] Budget hard stop terminates the agent and surfaces `BLOCKED` status to `GoalManager`
- [ ] Monitor background task consumes < 0.5% CPU when all agents are healthy

---

## 7. Agent Specifications

### ResearchAgent

```
Purpose:     Find, gather, and synthesize information from the web and documents
Tools:       WebSearchTool, HttpTool, FileTool (read only)
Model:       FAST (claude-3-5-haiku) for search queries; REASONING for synthesis
Workflow:    plan_research → execute_searches → synthesize → validate → report
Max tasks:   3 concurrent
Output:      Structured research summary with sources cited
```

**System prompt (loaded from `prompts/agents/research_agent.yaml`):**

```
You are a research specialist. Your job is to find accurate, current information
on the given topic. Always:
  - Search with specific, targeted queries
  - Cross-reference at least 2 sources before stating facts
  - Distinguish between verified facts and inferences
  - Cite sources in your output
  - Flag uncertainty rather than guessing
```

---

### CodingAgent

```
Purpose:     Write, debug, test, and refactor code
Tools:       BashTool, FileTool (read + write), WebSearchTool (for docs)
Model:       CODING (deepseek-coder-v2)
Workflow:    understand → research_codebase → write_code → run_tests → fix → commit → report
Max tasks:   1 concurrent (code writing is CPU-intensive and stateful)
Output:      Working code files + test results + commit hash
Max retries: 3 test-fix cycles before escalating to human
```

**System prompt:**

```
You are a senior software engineer. Write clean, tested, documented code.
Always:
  - Read existing code before writing new code
  - Follow the existing code style and conventions
  - Write or update tests for every function you write
  - Prefer simple solutions over clever ones
  - Never leave TODO comments — implement or raise an issue
```

---

### PlanningAgent

```
Purpose:     Create detailed plans, strategies, and timelines for complex goals
Tools:       WebSearchTool (for research), FileTool (write plan documents)
Model:       REASONING (claude-3-5-sonnet) with ToT strategy
Workflow:    analyze_goal → research_context → generate_strategy → evaluate → produce_plan → report
Max tasks:   2 concurrent
Output:      Structured plan document with phases, tasks, risks, timelines
```

---

### TestingAgent

```
Purpose:     Generate comprehensive test suites and validate code correctness
Tools:       BashTool (run tests), FileTool (read + write test files)
Model:       CODING (deepseek-coder-v2)
Workflow:    read_codebase → generate_test_cases → write_tests → run_tests → analyze_coverage → report
Max tasks:   1 concurrent
Output:      Test files + coverage report + pass/fail summary
Coverage:    Target ≥ 80% for all new code
```

---

### DataAgent

```
Purpose:     Fetch, clean, transform, and validate structured data
Tools:       HttpTool (fetch data), FileTool (read + write), BashTool (data processing scripts)
Model:       REASONING (claude-3-5-sonnet)
Workflow:    understand_schema → fetch_data → clean_data → transform_data → validate → report
Max tasks:   2 concurrent
Output:      Cleaned, transformed data files + validation report + schema documentation
```

---

## 8. LangGraph Workflow Diagrams

### ResearchAgent workflow

```
[START]
   ↓
[plan_research]         CoT: identify 3–5 search queries from task description
   ↓
[execute_searches]      WebSearchTool × N queries → list[SearchResult]
   ↓
[synthesize_findings]   REASONING model: combine results → structured output
   ↓
[validate_output] ──────────────────────────────────────────┐
   ↓ (valid)                                                │
[report_result]         Write to SharedWorkspace            │
   ↓                    Emit RESULT_READY on AgentBus       │
[END]                                                       │
                                                            │
[handle_error] ←────────────────────────────────────────────┘
   ↓ (retry_count < 2)
[execute_searches]  ← retry
   ↓ (retry_count >= 2)
[escalate]          → emit blocked status to GoalManager
```

### CodingAgent workflow

```
[START]
   ↓
[understand_task]       ReAct: clarify requirements, plan approach
   ↓
[research_codebase]     FileTool tree + read relevant files
   ↓
[write_code]            CODING model: generate implementation
   ↓
[run_tests] ────────────────────────────────────────────────────┐
   ↓ (exit_code = 0)                                            │
[commit]                git add + commit                        │
   ↓                                                            │
[report_result]                                                 │
   ↓                                                            │
[END]                                                           │
                                                                │
[analyze_failure] ←─────────────────────────────────────────────┘
   ↓                    Read TestResult.errors → reason about fix
[fix_code]              Apply patch via FileTool.write
   ↓
[run_tests]  ← retry (max 3 cycles)
   ↓ (retry_count > 3)
[handle_error] → escalate to human
```

---

## 9. Skill Catalog (Phase 3 built-ins)

All skills defined as YAML in `skills/catalog/`. Shipped with the system.

| Skill name           | Version | Description                                              | Steps         | Tools used           |
| -------------------- | ------- | -------------------------------------------------------- | ------------- | -------------------- |
| `analyze_code`       | 1.0.0   | Analyze code quality, find issues, suggest improvements  | 2 model calls | none                 |
| `summarize_document` | 1.0.0   | Summarize any text document into structured key points   | 1 model call  | none                 |
| `generate_tests`     | 1.0.0   | Generate pytest test cases for a given function or class | 2 model calls | none                 |
| `debug_error`        | 1.0.0   | Analyze an error message and stack trace, suggest fixes  | 2 model calls | WebSearch (optional) |
| `research_topic`     | 1.0.0   | Research a topic with web search + synthesis             | 3 steps       | WebSearch            |
| `generate_plan`      | 1.0.0   | Generate a structured plan for a described goal          | 2 model calls | none                 |

### Example: `debug_error` skill YAML

```yaml
name: debug_error
version: "1.0.0"
description: "Analyze an error message and stack trace, suggest root cause and fix"
tags: [debugging, coding, error-analysis]

inputs:
  error_message: string
  stack_trace: string
  code_context:
    type: string
    description: "The code surrounding the error location"
    required: false

outputs:
  root_cause: string
  explanation: string
  suggested_fix: string
  confidence: number

steps:
  - type: model_call
    id: analyze
    model_task_type: CODING
    template: prompts/skills/debug_analyze.yaml
    inputs:
      error_message: "{{inputs.error_message}}"
      stack_trace: "{{inputs.stack_trace}}"
      code_context: "{{inputs.code_context}}"
    outputs_to: analysis

  - type: model_call
    id: fix_suggestion
    model_task_type: CODING
    template: prompts/skills/debug_fix.yaml
    inputs:
      analysis: "{{analyze.analysis}}"
      code_context: "{{inputs.code_context}}"
    outputs_to: fix
    output_schema:
      root_cause: string
      explanation: string
      suggested_fix: string
      confidence: number
```

---

## 10. Data Models & Schemas

### New Postgres tables (Phase 3)

```sql
-- Agent handles (persistent record of all spawned agents)
CREATE TABLE agents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type            TEXT        NOT NULL,
    status          TEXT        NOT NULL DEFAULT 'SPAWNING',
    assigned_task_id TEXT       NOT NULL,
    session_id      UUID        NOT NULL,
    memory_namespace TEXT       NOT NULL,
    tool_scope      TEXT[]      NOT NULL DEFAULT '{}',
    spawned_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    terminated_at   TIMESTAMPTZ,
    final_cost_usd  FLOAT
);
CREATE INDEX ON agents (session_id, status);

-- Agent messages (audit log of all inter-agent communication)
CREATE TABLE agent_messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    from_agent_id   TEXT        NOT NULL,
    to_agent_id     TEXT,                    -- NULL = broadcast
    type            TEXT        NOT NULL,
    payload         JSONB       NOT NULL,
    session_id      UUID        NOT NULL,
    delivered_at    TIMESTAMPTZ,
    dropped_at      TIMESTAMPTZ,             -- set if TTL expired before delivery
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Monitor alerts
CREATE TABLE monitor_alerts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type            TEXT        NOT NULL,
    agent_id        TEXT        NOT NULL,
    session_id      UUID        NOT NULL,
    details         JSONB       NOT NULL,
    recommended_action TEXT,
    severity        TEXT        NOT NULL,
    resolved_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON monitor_alerts (session_id, type, created_at DESC);

-- Skill invocations (for evaluation and optimization in Phase 6)
CREATE TABLE skill_invocations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_name      TEXT        NOT NULL,
    skill_version   TEXT        NOT NULL,
    input_hash      TEXT        NOT NULL,
    cached          BOOLEAN     NOT NULL DEFAULT FALSE,
    cost_usd        FLOAT,
    duration_ms     INTEGER,
    quality_score   FLOAT,
    agent_id        TEXT,
    session_id      UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON skill_invocations (skill_name, created_at DESC);
```

### New API endpoints (Phase 3)

```
POST /agents/spawn                  Spawn a new agent for a task
DELETE /agents/{id}                 Terminate an agent
GET  /agents/{id}                   Get agent handle + status
GET  /agents/{id}/graph             Agent workflow as Mermaid diagram
POST /agents/{id}/pause             Pause agent execution
POST /agents/{id}/resume            Resume paused agent
GET  /session/{id}/agents           All agents in a session

GET  /skills                        List all registered skills
GET  /skills/{name}                 Get skill spec + version history
POST /skills/invoke                 Invoke a skill by name

GET  /monitor/alerts                Query alerts (filter: session, type, since)
POST /monitor/alerts/{id}/resolve   Mark alert as resolved
```

---

## 11. Technology Stack Additions

| Component                      | Purpose                              | Why added in Phase 3                          |
| ------------------------------ | ------------------------------------ | --------------------------------------------- |
| **LangGraph**                  | Agent workflow state machines        | Checkpointed, resumable agent execution       |
| **langgraph-checkpoint-redis** | Checkpoint persistence               | Store agent state in Redis between nodes      |
| **langchain-core**             | Prompt templates, runnable interface | Consistent model call interface across agents |
| **PyYAML**                     | Skill YAML loading                   | Already added in Phase 2                      |
| **networkx**                   | Already added in Phase 2             | —                                             |

```toml
# Add to pyproject.toml
langgraph = "^0.2"
langgraph-checkpoint-redis = "^0.1"
langchain-anthropic = "^0.2"
langchain-openai = "^0.2"
```

---

## 12. Multi-Agent Demo

At the end of Week 11, this demo must run end-to-end successfully.

### Demo goal

```
POST /goals/submit
{
  "description": "Build a Python web scraper for Hacker News that extracts top stories and saves them to a JSON file",
  "priority": 7,
  "submitter": "user_demo"
}
```

### Expected multi-agent execution

```
1. GoalManager: goal_id=goal_hn_scraper, status: PENDING → ACTIVE

2. TaskDecomposer produces 4-task graph:
   task_001: Research Python scraping libraries  → ResearchAgent
   task_002: Design data schema                  → PlanningAgent
   task_003: Implement scraper                   → CodingAgent (depends: 001, 002)
   task_004: Write tests                         → TestingAgent (depends: 003)

3. TaskScheduler:
   Batch 0: [task_001, task_002]    ← spawn ResearchAgent + PlanningAgent simultaneously
   Batch 1: [task_003]             ← spawn CodingAgent when batch 0 complete
   Batch 2: [task_004]             ← spawn TestingAgent when batch 1 complete

4. ResearchAgent (task_001):
   plan_research → execute_searches (3 queries) → synthesize
   Result written to SharedWorkspace: agents:{session}:shared:task_001:output
   Emits RESULT_READY on AgentBus

5. PlanningAgent (task_002) [concurrent with ResearchAgent]:
   analyze_goal → generate_schema → validate
   Result written to SharedWorkspace: agents:{session}:shared:task_002:output
   Emits RESULT_READY on AgentBus

6. CodingAgent (task_003) [starts after both task_001 and task_002 complete]:
   Reads SharedWorkspace for task_001 and task_002 outputs
   understand_task → research_codebase → write_code → run_tests → commit
   Tests fail first run → analyze_failure → fix_code → run_tests → pass
   Emits RESULT_READY

7. TestingAgent (task_004):
   Reads codebase written by CodingAgent
   generate_test_cases → write_tests → run_tests (100% pass) → analyze_coverage
   Emits RESULT_READY

8. GoalManager: all 4 tasks COMPLETED → goal status → COMPLETED
```

### Expected GET /goals/{id}/status response

```json
{
  "goal": {
    "id": "goal_hn_scraper",
    "description": "Build a Python web scraper for Hacker News...",
    "status": "COMPLETED"
  },
  "task_graph": {
    "total_tasks": 4,
    "tasks_completed": 4,
    "tasks_failed": 0
  },
  "agents": [
    {
      "id": "agent_001",
      "type": "ResearchAgent",
      "status": "COMPLETED",
      "cost_usd": 0.0018
    },
    {
      "id": "agent_002",
      "type": "PlanningAgent",
      "status": "COMPLETED",
      "cost_usd": 0.0031
    },
    {
      "id": "agent_003",
      "type": "CodingAgent",
      "status": "COMPLETED",
      "cost_usd": 0.0142
    },
    {
      "id": "agent_004",
      "type": "TestingAgent",
      "status": "COMPLETED",
      "cost_usd": 0.0055
    }
  ],
  "total_cost_usd": 0.0246,
  "wall_clock_minutes": 7.2
}
```

### Phase 3 capability matrix

| Capability                             | Status     | Notes                                 |
| -------------------------------------- | ---------- | ------------------------------------- |
| Spawn specialized agents on demand     | ✅ Yes     | 5 agent types, lifecycle managed      |
| Run agents concurrently                | ✅ Yes     | asyncio.TaskGroup, max 5 per session  |
| Resume agent from crash via checkpoint | ✅ Yes     | LangGraph + Redis checkpointer        |
| Share artifacts between agents         | ✅ Yes     | SharedWorkspace + AgentBus            |
| Invoke reusable skills                 | ✅ Yes     | 6 built-in skills, cached, composable |
| Detect stuck / looping agents          | ✅ Yes     | AgentMonitor + heartbeat              |
| Enforce budget limits per session      | ✅ Yes     | CostLedger hard stop at 100%          |
| Execute code in isolated sandbox       | ⏳ Phase 4 | Docker sandbox in Phase 4             |
| Full git workflow (branches, PRs)      | ⏳ Phase 4 | Git tools in Phase 4                  |
| Browser automation                     | ⏳ Phase 4 | Playwright in Phase 4                 |

---

## 13. Risk Register

| Risk                                    | Level     | Description                                                       | Mitigation                                                                                                                       |
| --------------------------------------- | --------- | ----------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| LangGraph checkpoint bloat              | 🔴 High   | Every node checkpoint writes to Redis; long workflows fill memory | Set 2h TTL on all checkpoints. Cap `AgentState.steps` at 50 entries (summarize older steps). Monitor Redis memory usage.         |
| asyncio.TaskGroup exception propagation | 🔴 High   | One failing agent cancels all sibling agents in the group         | Use `asyncio.gather(..., return_exceptions=True)` instead of `TaskGroup`. Handle per-agent exceptions individually.              |
| Skill YAML injection                    | 🟡 Medium | Template variables in skill YAML could be exploited               | Sanitize all `{{inputs.*}}` values before template rendering. Never `eval()` YAML values. Use Jinja2 with sandboxed environment. |
| Agent memory namespace collision        | 🟡 Medium | Two sessions with same agent_id overwrite each other's namespace  | Namespace key always includes both `session_id` AND `agent_id`. Add assertion on namespace write that session_id matches.        |
| Collaboration bus backpressure          | 🟡 Medium | Slow consumer agent lets AgentBus queue grow unbounded            | Cap queue size per agent at 100 messages. Emit `QUEUE_FULL` alert and drop oldest non-critical messages.                         |
| Skill cache stale results               | 🟡 Medium | Cached skill result is used after underlying code has changed     | Cache keys include skill `version`. Bumping version always misses cache. Add `POST /skills/{name}/invalidate` admin endpoint.    |
| LangGraph version compatibility         | 🟢 Low    | LangGraph API changes between 0.1 and 0.2                         | Pin exact version in `pyproject.toml`. Run CI against pinned version. Review changelog before upgrading.                         |

---

## 14. Definition of Done

Phase 3 is complete when **all nine** conditions below are true:

- [ ] All 16 acceptance criteria pass in CI (`pytest -m acceptance -k phase3`)
- [ ] Multi-agent demo: 4-agent goal completes with all tasks `COMPLETED` and results in `SharedWorkspace`
- [ ] Concurrent agents: 5 agents run simultaneously on a 5-task goal without data races
- [ ] Checkpoint/resume: killed agent (simulated `SIGKILL`) resumes from correct checkpoint on restart
- [ ] Skill cache: identical `analyze_code` invocations use cache on second call (no model API call)
- [ ] Monitor: stuck agent alert fires within 40s of heartbeat absence
- [ ] No agent can read another session's `SharedWorkspace` keys (isolation test)
- [ ] Test coverage ≥ 80% across all Phase 3 modules (`agents/`, `collaboration/`, `skills/`)
- [ ] `GET /agents/{id}/graph` returns valid Mermaid syntax for all 5 agent types

> When all nine conditions above are true, Phase 3 is complete and **Phase 4: Coding Agent Environment** can begin.

---

_Cognitive AI OS — Phase 3 Agent Orchestration · Detailed implementation plan_
