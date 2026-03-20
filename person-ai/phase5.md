# Phase 5: Persistent Runtime — Detailed Implementation Plan

> **Cognitive AI OS** · Weeks 16–19 · 5 Features · 32 Tasks · 17 Acceptance Tests

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Phase 4 Must Have Delivered](#2-what-phase-4-must-have-delivered)
3. [Build Order](#3-build-order)
4. [Repository Changes](#4-repository-changes)
5. [Week-by-Week Plan](#5-week-by-week-plan)
   - [Week 16 — Persistent event loop + goal tracking](#week-16--persistent-event-loop--goal-tracking)
   - [Week 17 — Distributed task queue](#week-17--distributed-task-queue)
   - [Week 18 — Vector memory + knowledge graph](#week-18--vector-memory--knowledge-graph)
   - [Week 19 — Observability + debug console + integration](#week-19--observability--debug-console--integration)
6. [Feature Specifications](#6-feature-specifications)
   - [F5.1 Persistent event loop + goal tracking](#f51-persistent-event-loop--goal-tracking)
   - [F5.2 Distributed task queue (Celery + Redis)](#f52-distributed-task-queue-celery--redis)
   - [F5.3 Vector memory + knowledge graph](#f53-vector-memory--knowledge-graph)
   - [F5.4 OpenTelemetry tracing + metrics](#f54-opentelemetry-tracing--metrics)
   - [F5.5 Structured logging + debug console](#f55-structured-logging--debug-console)
7. [Event Loop Architecture](#7-event-loop-architecture)
8. [Memory Architecture (All Tiers)](#8-memory-architecture-all-tiers)
9. [Observability Stack](#9-observability-stack)
10. [Data Models & Schemas](#10-data-models--schemas)
11. [Technology Stack Additions](#11-technology-stack-additions)
12. [Persistent Runtime Demo](#12-persistent-runtime-demo)
13. [Risk Register](#13-risk-register)
14. [Definition of Done](#14-definition-of-done)

---

## 1. Executive Summary

Phase 5 makes the system **alive**. Where Phase 4 gave the system hands to write and execute code, Phase 5 gives it a heartbeat — a continuously running event loop that wakes on triggers, processes goals without human prompting, and runs indefinitely with full production observability.

At the end of Week 19, the system can:

- Run continuously as a persistent async process, waking on cron schedules, webhooks, and user events
- Resume in-progress goals after process restarts — no goal is ever lost
- Distribute heavy agent tasks across Celery workers for horizontal scale
- Search its own past work semantically via vector memory (Qdrant)
- Map entity relationships in a knowledge graph (Neo4j)
- Produce complete distributed traces of every action via OpenTelemetry
- Surface live agent state and logs via a real-time debug console

**The system becomes a persistent AI runtime — not a request-response API.**

```
Phase 4 was:  POST /task → agent executes → return result (request-response)
Phase 5 is:   cron/webhook/event → event loop wakes → goal processed → knowledge updated (persistent)
```

### What changes from Phase 4

| Dimension        | Phase 4                            | Phase 5                                             |
| ---------------- | ---------------------------------- | --------------------------------------------------- |
| Execution model  | Request-response via HTTP          | Persistent event loop, always running               |
| Goal persistence | Lost on process restart            | Survives restart via Postgres                       |
| Task execution   | asyncio in main process            | Celery workers (horizontally scalable)              |
| Memory           | Tier 1 (Redis) + Tier 2 (Postgres) | + Tier 3 (Qdrant vectors) + Tier 4 (Neo4j graph)    |
| Observability    | Basic structlog                    | OpenTelemetry traces + Prometheus metrics + Grafana |
| Triggers         | HTTP POST only                     | HTTP + cron + webhook + pub/sub events              |
| Debug visibility | `/memory/debug` endpoint           | Live SSE debug console with filtering               |

---

## 2. What Phase 4 Must Have Delivered

Before starting Phase 5, verify all Phase 4 acceptance criteria pass:

| Module                  | Required capability                                                  |
| ----------------------- | -------------------------------------------------------------------- |
| `sandbox`               | Docker sandbox creates, executes, destroys; resource limits enforced |
| `bash_tool` (sandboxed) | Executes in sandbox; path security works; timeout enforced           |
| `file_tool` (sandboxed) | Atomic writes; `PathSecurityError` on traversal; ripgrep search      |
| `git_tool`              | Clone → branch → commit → push → PR full workflow                    |
| `browser_tool`          | navigate + screenshot + extract working in sandbox                   |
| `test_runner_tool`      | pytest + jest results parsed into `TestResult`; coverage measured    |
| `coding_agent` (full)   | 9-node workflow; 3-cycle fix loop; `HumanEscalation` on exhaustion   |

> **Do not start Phase 5 if any Phase 4 acceptance test is failing.**

---

## 3. Build Order

```
1. GoalPersistence layer          ← goals survive restart; everything depends on this
         ↓
2. EventLoop                      ← the heartbeat; consumes events from all sources
         ↓
3. EventSources (cron, webhook)   ← feed events into the loop
         ↓
4. Celery task queue              ← offloads heavy agent work from event loop
         ↓
5. VectorMemory (Qdrant)          ← semantic search over past work; Tier 3
         ↓
6. KnowledgeGraph (Neo4j)         ← entity relationships; Tier 4
         ↓
7. MemoryRetriever                ← hybrid search across Tier 1–4
         ↓
8. OpenTelemetry instrumentation  ← traces + metrics; wraps all existing modules
         ↓
9. StructuredLogging + DebugConsole ← last: wraps everything with visibility
```

---

## 4. Repository Changes

```
ai_os/
├── core/                            # Phase 1–4 (unchanged)
├── cognitive/                       # Phase 2 (unchanged)
├── planning/                        # Phase 2 (unchanged)
├── agents/                          # Phase 3–4 (unchanged)
├── sandbox/                         # Phase 4 (unchanged)
├── tools/                           # Phase 4 (unchanged)
│
├── runtime/                         # NEW in Phase 5
│   ├── event_loop.py                # Main persistent event loop
│   ├── event_sources/
│   │   ├── cron_source.py           # APScheduler-based cron events
│   │   ├── webhook_source.py        # HTTP webhook receiver
│   │   ├── pubsub_source.py         # Redis pub/sub event source
│   │   └── user_event_source.py    # Events from HTTP API
│   ├── goal_persistence.py          # Reload goals on startup
│   ├── graceful_shutdown.py         # SIGTERM/SIGINT handler
│   └── scheduler.py                # APScheduler wrapper
│
├── queue/                           # NEW in Phase 5
│   ├── celery_app.py                # Celery app configuration
│   ├── tasks.py                     # @app.task definitions
│   ├── priority_router.py           # Route tasks to high/normal/low queues
│   ├── dead_letter.py              # Dead-letter queue monitor
│   └── worker_health.py            # Worker health check + autoscale signal
│
├── memory/                          # EXTENDED in Phase 5
│   ├── client.py                    # Phase 1 (unchanged)
│   ├── working.py                   # Phase 1 (unchanged)
│   ├── session.py                   # Phase 1 (unchanged)
│   ├── router.py                    # UPDATED: routes to all 4 tiers
│   ├── vector_memory.py             # NEW: Qdrant client wrapper
│   ├── knowledge_graph.py           # NEW: Neo4j async driver wrapper
│   ├── retriever.py                 # NEW: hybrid search (vector + BM25)
│   └── entity_extractor.py         # NEW: NER → knowledge graph population
│
├── observability/                   # NEW in Phase 5
│   ├── tracing.py                   # OpenTelemetry tracer setup
│   ├── metrics.py                   # Prometheus metrics definitions
│   ├── decorators.py                # @trace_agent_action, @trace_model_call, etc.
│   ├── debug_console.py             # SSE debug stream endpoint
│   └── log_sanitizer.py            # Extended from Phase 1 secrets/cache.py
│
├── logging_config.py                # UPDATED: structlog JSON config
│
├── docker-compose.yml               # UPDATED: add Qdrant, Neo4j, Celery worker,
│                                    #          Prometheus, Grafana, Jaeger/Tempo
│
└── tests/
    ├── test_event_loop.py           # NEW
    ├── test_celery_queue.py         # NEW
    ├── test_vector_memory.py        # NEW
    ├── test_knowledge_graph.py      # NEW
    ├── test_memory_retriever.py     # NEW
    ├── test_tracing.py              # NEW
    └── test_debug_console.py       # NEW
```

---

## 5. Week-by-Week Plan

### Week 16 — Persistent event loop + goal tracking

> Days 76–80. The heartbeat: a continuously running process that wakes on triggers and survives restarts.

#### Day 76: GoalPersistence layer

1. Implement `GoalPersistence.load_pending(session_id=None) → list[Goal]`:
   - Query Postgres `goals` table: `WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED')`
   - Deserialize to `Goal` objects
   - Re-enqueue into `GoalManager` priority queue
2. Implement `GoalPersistence.save(goal: Goal) → None`: upsert to `goals` table on every status change
3. Implement `GoalPersistence.load_task_graphs(goal_ids) → dict[UUID, TaskGraph]`:
   - Load in-progress `TaskGraph` objects for active goals
   - Re-enqueue incomplete `Task` objects to `TaskScheduler`
4. Write unit tests: 3 pending goals persisted → process kill → restart → all 3 re-enqueued correctly

#### Days 77–78: EventLoop core

1. Define `SystemEvent` dataclass:
   ```python
   SystemEvent {
       id: UUID
       type: EventType        # GOAL_SUBMITTED | WEBHOOK | CRON | USER_MESSAGE | TASK_COMPLETE
       payload: dict
       source: str            # which EventSource emitted this
       session_id: str | None
       created_at: datetime
       priority: int = 5      # 1 (high) to 10 (low)
   }
   ```
2. Implement `EventLoop` as a long-running `asyncio` coroutine:
   ```python
   async def run(self) -> None:
       await self._startup()
       try:
           while self._running:
               event = await asyncio.wait_for(
                   self._event_queue.get(),
                   timeout=IDLE_POLL_INTERVAL_S  # 0.1s idle sleep
               )
               await self._process_event(event)
       except asyncio.CancelledError:
           pass
       finally:
           await self._shutdown()
   ```
3. Implement `_startup()`:
   - Connect to Postgres, Redis, Qdrant, Neo4j
   - Load pending goals via `GoalPersistence.load_pending()`
   - Start all `EventSource` background tasks
   - Start `AgentMonitor` background task
4. Implement `_process_event(event)`:
   - Route by `EventType` to handler: `_handle_goal_submitted`, `_handle_task_complete`, etc.
   - Log every event with structured context
5. Write tests: idle loop consumes < 1% CPU over 30s; pending goal re-enqueued after restart

#### Day 79: EventSources

1. Implement `CronSource`:
   - Load cron schedules from `config/schedules.yaml`
   - Use `APScheduler AsyncIOScheduler` to emit `CRON` events on schedule
   - Cron expression format: standard 5-field (`minute hour day month weekday`)
   - Emit `SystemEvent(type=EventType.CRON, payload={"schedule_id": ..., "goal": ...})`
2. Implement `WebhookSource`:
   - FastAPI route: `POST /webhooks/{source_name}`
   - Validate HMAC signature if `WEBHOOK_SECRET` configured for source
   - Emit `SystemEvent(type=EventType.WEBHOOK, payload=request.json())`
3. Implement `PubSubSource`:
   - Subscribe to Redis pub/sub channel `ai_os:events:{env}`
   - Parse JSON messages → emit `SystemEvent`
4. Write tests: cron event fires within 5s of scheduled time; webhook validates HMAC correctly

#### Day 80: GracefulShutdown handler

1. Install `signal.signal(SIGTERM, handler)` and `signal.signal(SIGINT, handler)` in main process
2. On signal received:
   - Set `EventLoop._running = False`
   - Wait for current `_process_event` to complete (max 30s)
   - Call `AgentManager.checkpoint_all()` for all active agents
   - Call `GoalPersistence.save_all()` for all in-progress goals
   - Flush all pending log records
   - Exit with code 0
3. Implement `EventLoop.restart_from_checkpoint()`: re-load goals + agent states after restart
4. Write tests: SIGTERM during goal processing → goal status is `ACTIVE` after restart (not `PENDING`)

---

### Week 17 — Distributed task queue

> Days 81–85. Move heavy agent work out of the event loop into scalable Celery workers.

#### Days 81–82: Celery app + task definitions

1. Implement `celery_app.py`:

   ```python
   from celery import Celery

   app = Celery("ai_os")
   app.config_from_object({
       "broker_url": settings.REDIS_URL,
       "result_backend": settings.REDIS_URL,
       "task_serializer": "json",
       "result_serializer": "json",
       "accept_content": ["json"],
       "task_track_started": True,
       "task_acks_late": True,          # don't ack until task completes
       "worker_prefetch_multiplier": 1, # one task at a time per worker
       "task_routes": {
           "queue.tasks.execute_agent":  {"queue": "agents"},
           "queue.tasks.run_skill":      {"queue": "skills"},
           "queue.tasks.call_tool":      {"queue": "tools"},
       }
   })
   ```

2. Define three priority queues:
   - `high`: interactive user tasks — started within 500ms
   - `normal`: background agent tasks — started within 5s
   - `low`: batch processing — best-effort
3. Implement `@app.task` for:
   - `execute_agent(agent_type, task_dict, session_id) → AgentResult`
   - `run_skill(skill_name, version, inputs, session_id) → SkillResult`
   - `call_tool(tool_name, args, agent_id, session_id) → ToolResult`
4. Write unit tests: task routes to correct queue; `acks_late=True` confirmed

#### Day 83: PriorityRouter + retry policy

1. Implement `PriorityRouter.route(task_type: str, context: dict) → str`:
   ```python
   PRIORITY_MAP = {
       "user_triggered": "high",
       "agent_action": "normal",
       "skill_invocation": "normal",
       "batch_processing": "low",
       "cron_triggered": "low",
   }
   ```
2. Implement retry policy:
   ```python
   @app.task(
       bind=True,
       max_retries=3,
       default_retry_delay=5,          # base delay seconds
       retry_backoff=True,             # exponential: 5s, 10s, 20s
       retry_backoff_max=60,
       retry_jitter=True               # add random jitter to prevent thundering herd
   )
   def execute_agent(self, ...):
       try:
           ...
       except Exception as exc:
           raise self.retry(exc=exc)
   ```
3. Write tests: task failing 3× appears in dead-letter queue; retry delays are exponential

#### Day 84: DeadLetterMonitor + WorkerHealthCheck

1. Implement `DeadLetterMonitor` as a background `asyncio.Task`:
   - Poll Celery `failed` state results every 60s
   - For each failed task: create `MonitorAlert(type=AlertType.TASK_FAILED)` → dispatch to `AgentMonitor`
   - Store failed task details in Postgres `failed_tasks` table
2. Implement `WorkerHealthCheck`:
   - `celery inspect ping` every 30s via `app.control.inspect().ping()`
   - If no workers respond within 5s: emit `MonitorAlert(type=AlertType.NO_WORKERS)`
   - Expose worker count in `GET /health` response
3. Write tests: all workers down → `NO_WORKERS` alert within 35s; failed task logged in Postgres

#### Day 85: EventLoop → Celery integration

1. Update `EventLoop._handle_goal_submitted()`:
   - Instead of calling `AgentManager.spawn()` directly: `execute_agent.apply_async(args=[...], queue="normal")`
2. Update `EventLoop._handle_task_complete()`:
   - Called by Celery task completion callback
   - Updates `TaskStatusTracker`, triggers next batch via `TaskScheduler`
3. Implement Celery task result callback:
   ```python
   @task_success.connect
   def on_task_success(result, **kwargs):
       asyncio.run(event_loop.emit(SystemEvent(
           type=EventType.TASK_COMPLETE,
           payload={"result": result}
       )))
   ```
4. Integration test: submit goal → event loop picks up → dispatches to Celery → worker executes → result returned to loop

---

### Week 18 — Vector memory + knowledge graph

> Days 86–90. Long-term semantic memory and entity relationship tracking.

#### Days 86–87: VectorMemory (Qdrant)

1. Install and configure Qdrant via Docker Compose
2. Implement `VectorMemory`:
   - One Qdrant collection per session: `session_{session_id}` (created on first use)
   - Vector dimension: 1536 (text-embedding-3-small) or 768 (nomic-embed-text for local)
3. Implement `VectorMemory.store(content, type, metadata, session_id) → str`:
   ```python
   async def store(self, content: str, type: str, metadata: dict, session_id: str) -> str:
       embedding = await model_router.route(TaskType.EMBEDDING).generate(content)
       point_id = str(uuid4())
       await self.client.upsert(
           collection_name=f"session_{session_id}",
           points=[PointStruct(
               id=point_id,
               vector=embedding.vector,
               payload={
                   "content": content,
                   "type": type,
                   "session_id": session_id,
                   "created_at": datetime.utcnow().isoformat(),
                   **metadata
               }
           )]
       )
       return point_id
   ```
4. Implement `VectorMemory.search(query, top_k=5, filters=None, session_id=None) → list[MemoryMatch]`:
   ```python
   MemoryMatch {
       id: str
       content: str
       score: float        # cosine similarity 0.0–1.0
       type: str
       metadata: dict
       created_at: str
   }
   ```
5. Implement `VectorMemory.delete(point_id, session_id) → None`
6. Write tests: store 100 docs → search returns correct top-3 for 5 test queries; cross-session isolation

#### Days 88–89: KnowledgeGraph (Neo4j)

1. Install and configure Neo4j via Docker Compose (community edition)
2. Implement `KnowledgeGraph` using `neo4j` async Python driver:
3. Implement `KnowledgeGraph.create_entity(name, type, properties, session_id) → str`:
   ```python
   async def create_entity(self, name: str, type: str, properties: dict, session_id: str) -> str:
       async with self.driver.session() as session:
           result = await session.run(
               """
               MERGE (e:Entity {name: $name, session_id: $session_id})
               SET e.type = $type, e.updated_at = datetime()
               SET e += $properties
               RETURN elementId(e) as id
               """,
               name=name, session_id=session_id, type=type, properties=properties
           )
           record = await result.single()
           return record["id"]
   ```
4. Implement `KnowledgeGraph.add_relation(from_id, relation_type, to_id, weight=1.0) → None`
5. Implement `KnowledgeGraph.query_subgraph(entity_name, depth=2, session_id=None) → SubGraph`:
   ```python
   SubGraph {
       entities: list[Entity]
       relations: list[Relation]
   }
   Entity  { id: str, name: str, type: str, properties: dict }
   Relation { from_id: str, type: str, to_id: str, weight: float }
   ```
6. Write tests: entity creation + relation + subgraph query returns correct structure; cross-session isolation

#### Day 90: MemoryRetriever + EntityExtractor + MemoryRouter update

1. Implement `MemoryRetriever.hybrid_search(query, session_id, top_k=10) → list[MemoryMatch]`:
   - Run vector search (Qdrant) in parallel with keyword search (Postgres full-text)
   - Fuse results using Reciprocal Rank Fusion (RRF):

     ```python
     def rrf_score(rank: int, k: int = 60) -> float:
         return 1.0 / (k + rank)

     def reciprocal_rank_fusion(
         vector_results: list[MemoryMatch],
         keyword_results: list[MemoryMatch],
         k: int = 60
     ) -> list[MemoryMatch]:
         scores = defaultdict(float)
         for rank, match in enumerate(vector_results):
             scores[match.id] += rrf_score(rank, k)
         for rank, match in enumerate(keyword_results):
             scores[match.id] += rrf_score(rank, k)
         # Sort by fused score, return top_k
         return sorted(all_matches, key=lambda m: scores[m.id], reverse=True)[:top_k]
     ```

2. Implement `EntityExtractor.extract(text, session_id) → list[Entity]`:
   - Call `FAST` model with NER prompt: extract `(entity_name, entity_type)` pairs
   - Auto-populate `KnowledgeGraph` with extracted entities and inferred relations
3. Update `MemoryRouter` to route to all 4 tiers:
   - Tier 1 (Redis): TTL < 3600s, size < 2MB → working memory
   - Tier 2 (Postgres): structured facts, session data → session memory
   - Tier 3 (Qdrant): text content, embeddings → vector memory
   - Tier 4 (Neo4j): entity relations → knowledge graph
4. Wire `EntityExtractor` into agent `report_result` node: extract entities from all agent outputs

---

### Week 19 — Observability + debug console + integration

> Days 91–95. Full production observability and the persistent runtime demo.

#### Days 91–92: OpenTelemetry tracing + Prometheus metrics

1. Configure OpenTelemetry SDK:

   ```python
   from opentelemetry import trace
   from opentelemetry.sdk.trace import TracerProvider
   from opentelemetry.sdk.trace.export import BatchSpanProcessor
   from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
   from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
   from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor
   from opentelemetry.instrumentation.redis import RedisInstrumentor

   provider = TracerProvider(resource=Resource({"service.name": "ai_os"}))
   provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=OTLP_ENDPOINT)))
   trace.set_tracer_provider(provider)

   FastAPIInstrumentor.instrument_app(app)
   AsyncPGInstrumentor().instrument()
   RedisInstrumentor().instrument()
   ```

2. Implement custom span decorators:
   ```python
   def trace_agent_action(func):
       @wraps(func)
       async def wrapper(*args, **kwargs):
           tracer = trace.get_tracer(__name__)
           with tracer.start_as_current_span(f"agent.{func.__name__}") as span:
               span.set_attribute("agent.id", kwargs.get("agent_id", "unknown"))
               span.set_attribute("agent.type", kwargs.get("agent_type", "unknown"))
               span.set_attribute("task.id", kwargs.get("task_id", "unknown"))
               result = await func(*args, **kwargs)
               span.set_attribute("cost.usd", getattr(result, "cost_usd", 0))
               return result
       return wrapper
   ```
3. Implement Prometheus metrics:

   ```python
   from prometheus_client import Counter, Histogram, Gauge

   agent_actions_total = Counter(
       "agent_actions_total",
       "Total agent actions executed",
       ["agent_type", "action", "status"]
   )
   model_cost_usd_total = Counter(
       "model_cost_usd_total",
       "Total cost of model API calls in USD",
       ["model", "task_type"]
   )
   task_duration_seconds = Histogram(
       "task_duration_seconds",
       "Task execution duration",
       ["agent_type", "task_type"],
       buckets=[1, 5, 15, 30, 60, 120, 300, 600]
   )
   active_agents_gauge = Gauge(
       "active_agents",
       "Number of currently active agents",
       ["session_id"]
   )
   goal_queue_depth = Gauge(
       "goal_queue_depth",
       "Number of pending goals in queue"
   )
   ```

4. Add `GET /metrics` endpoint for Prometheus scraping (prometheus_client ASGI app)
5. Write tests: complete goal execution produces root trace with correct child spans; `model_cost_usd_total` matches cost ledger within 1%

#### Day 93: Grafana dashboard setup

1. Add Grafana to Docker Compose with provisioned datasources (Prometheus + Jaeger/Tempo)
2. Create pre-built dashboard JSON with panels:
   - **Cost panel**: `rate(model_cost_usd_total[5m])` — cost per minute by model
   - **Latency panel**: `histogram_quantile(0.99, task_duration_seconds_bucket)` — P99 task duration
   - **Error rate panel**: `rate(agent_actions_total{status="failed"}[5m])` — agent failure rate
   - **Active agents panel**: `active_agents` gauge — live agent count
   - **Queue depth panel**: `goal_queue_depth` — pending goals
   - **Trace explorer**: Jaeger UI link from Grafana
3. Store dashboard JSON in `observability/dashboards/ai_os_overview.json`
4. Write test: Grafana dashboard JSON is valid (parseable by `grafanalib`)

#### Days 94–95: Structured logging + debug console + full integration

**Day 94 — Structured logging:**

1. Update `logging_config.py` with full structlog configuration:

   ```python
   import structlog

   structlog.configure(
       processors=[
           structlog.contextvars.merge_contextvars,       # inject agent_id, task_id, session_id
           structlog.processors.add_log_level,
           structlog.processors.TimeStamper(fmt="iso"),
           LogSanitizer(),                                 # redact secrets (Phase 1)
           structlog.processors.JSONRenderer()            # output as JSON
       ],
       wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
       logger_factory=structlog.PrintLoggerFactory()
   )
   ```

2. Implement `LogContextMiddleware`: inject `session_id`, `request_id` into structlog contextvars on every request
3. Patch all Phase 1–4 modules to use `structlog.get_logger()` instead of `logging.getLogger()`
4. Write test: every log line is valid JSON; secret value in payload is replaced with `[REDACTED]`

**Day 95 — Debug console + full integration:**

1. Implement `DebugConsole`:
   - `GET /debug/stream?session_id=&level=&agent_id=` → SSE stream of filtered log events
   - Internal: `asyncio.Queue` per connected client; structlog processor pushes to queues
   - Filter by `session_id`, `level` (DEBUG/INFO/WARNING/ERROR), `agent_id`
2. Implement simple HTML debug UI at `GET /debug`:
   - Plain HTML + JavaScript; connects to `/debug/stream`
   - Displays live log entries in scrolling list
   - Filter controls for level and session
3. Integration test: submit cron goal → event loop processes → agents execute → traces visible in Jaeger → metrics updated in Prometheus → logs visible in debug console
4. Run all 17 acceptance tests: `pytest -m acceptance -k phase5`

---

## 6. Feature Specifications

---

### F5.1 Persistent event loop + goal tracking

> **Tag:** Runtime · **Week:** 16, Days 77–80

#### Purpose

The system's **heartbeat**. A continuously running `asyncio` event loop that processes events from multiple sources (cron, webhooks, user HTTP, pub/sub), dispatches goal processing without human triggers, and persists all goal state so nothing is lost on process restart.

#### Inputs

```python
SystemEvent {
    id: UUID
    type: EventType
    payload: dict
    source: str           # "cron" | "webhook" | "pubsub" | "api" | "internal"
    session_id: str | None
    created_at: datetime
    priority: int         # 1 (highest) to 10 (lowest)
}

class EventType(str, Enum):
    GOAL_SUBMITTED  = "goal_submitted"
    WEBHOOK         = "webhook"
    CRON            = "cron"
    USER_MESSAGE    = "user_message"
    TASK_COMPLETE   = "task_complete"
    AGENT_FAILED    = "agent_failed"
    SYSTEM_ALERT    = "system_alert"
```

#### Outputs

```python
EventProcessed {
    event_id: UUID
    handler: str          # which handler processed the event
    duration_ms: int
    result: str           # "dispatched" | "queued" | "ignored" | "error"
}

GoalStatusUpdate {
    goal_id: UUID
    old_status: GoalStatus
    new_status: GoalStatus
    updated_at: datetime
}
```

#### Cron Schedule Config (`config/schedules.yaml`)

```yaml
schedules:
  - id: weekly_research_summary
    cron: "0 9 * * MON" # Every Monday at 9:00 AM
    goal: "Research and summarize the most important AI papers published this week"
    priority: 5
    session_id: system

  - id: daily_health_check
    cron: "0 8 * * *" # Every day at 8:00 AM
    goal: "Check all monitored services and report any anomalies"
    priority: 3
    session_id: system

  - id: hourly_queue_flush
    cron: "0 * * * *" # Every hour
    goal: "Process any backlogged tasks in the low-priority queue"
    priority: 8
    session_id: system
```

#### Startup Sequence

```python
async def _startup(self) -> None:
    log.info("event_loop.starting")

    # 1. Connect to all data stores
    await self._connect_stores()

    # 2. Reload pending goals from Postgres
    pending_goals = await GoalPersistence.load_pending()
    for goal in pending_goals:
        await self._goal_manager.requeue(goal)
    log.info("event_loop.goals_reloaded", count=len(pending_goals))

    # 3. Reload in-progress task graphs
    active_goals = [g for g in pending_goals if g.status == GoalStatus.ACTIVE]
    for goal in active_goals:
        graph = await GoalPersistence.load_task_graph(goal.id)
        if graph:
            await self._task_scheduler.resume(graph)

    # 4. Start event sources
    for source in self._event_sources:
        await source.start()

    # 5. Start background monitors
    asyncio.create_task(self._agent_monitor.run())
    asyncio.create_task(self._dead_letter_monitor.run())

    log.info("event_loop.started")
```

#### Shutdown Sequence

```python
async def _shutdown(self) -> None:
    log.info("event_loop.shutting_down")

    # 1. Stop accepting new events
    for source in self._event_sources:
        await source.stop()

    # 2. Checkpoint all active agents (max 30s)
    await asyncio.wait_for(
        self._agent_manager.checkpoint_all(),
        timeout=30.0
    )

    # 3. Save all goal states
    await GoalPersistence.save_all(self._goal_manager.list_all())

    # 4. Flush logs
    await asyncio.sleep(0.5)

    log.info("event_loop.shutdown_complete")
```

#### Contracts & Invariants

- Event loop **never exits** except on `SIGTERM` or `SIGINT` with graceful shutdown
- Idle cycle time < 100ms — `asyncio.wait_for` with `timeout=0.1` prevents busy-wait
- All goal state persisted to Postgres on every status change — no in-memory-only state
- Cron expressions use standard 5-field format (minute hour day month weekday)
- Goal re-enqueue on startup is idempotent — duplicate submission raises `GoalAlreadyActive`, not a crash
- Webhook HMAC validation is mandatory when `WEBHOOK_SECRET_{SOURCE_NAME}` env var is set

#### Implementation Steps

1. Define `SystemEvent`, `EventType`, `EventProcessed` dataclasses
2. Implement `EventLoop` class with `asyncio.Queue` as internal event bus
3. Implement `_startup()` with goal reload and source start
4. Implement `_process_event(event)` router: dispatch by `EventType` to handler methods
5. Implement `GoalPersistence.load_pending()` + `GoalPersistence.save(goal)`
6. Implement `CronSource` using `APScheduler AsyncIOScheduler`
7. Implement `WebhookSource` as FastAPI router mounted at `/webhooks`
8. Implement `GracefulShutdown`: signal handlers → `EventLoop.stop()` → checkpoint → save → exit
9. Wire `EventLoop` as the main entrypoint: `python -m ai_os.runtime.event_loop`

#### Acceptance Criteria

- [ ] Process restart with 3 pending goals: all 3 re-enqueued within 10s of startup
- [ ] Idle loop consumes < 1% CPU over a 60s observation window (profiled with `py-spy`)
- [ ] Cron goal triggers within 5s of scheduled time (tested with 1-minute cron)
- [ ] SIGTERM during active goal processing: goal status is `ACTIVE` after restart (not `PENDING` or lost)

---

### F5.2 Distributed task queue (Celery + Redis)

> **Tag:** Runtime · **Week:** 17, Days 81–85

#### Purpose

Decouple task submission from execution. Heavy agent tasks — which can run for minutes — are dispatched to Celery workers running in separate processes. This prevents the event loop from blocking, enables horizontal scaling (add more workers), and provides built-in retry semantics and dead-letter handling.

#### Inputs

```python
TaskEnqueue {
    task_fn: str            # "queue.tasks.execute_agent" | "queue.tasks.run_skill"
    args: list
    kwargs: dict
    priority: QueuePriority  # HIGH | NORMAL | LOW
    max_retries: int = 3
    eta: datetime | None    # scheduled execution time (None = immediate)
    task_id: str | None     # idempotency key
}

class QueuePriority(str, Enum):
    HIGH   = "high"     # interactive user tasks — target start: < 500ms
    NORMAL = "normal"   # background agent tasks — target start: < 5s
    LOW    = "low"      # batch/cron processing — best-effort
```

#### Outputs

```python
AsyncResult {
    task_id: str
    status: str    # PENDING | STARTED | SUCCESS | FAILURE | RETRY | REVOKED
    result: Any | None
    traceback: str | None
    date_done: datetime | None
}
```

#### Queue Configuration

```python
CELERY_QUEUES = {
    "high": {
        "exchange": "high",
        "routing_key": "high",
        "queue_arguments": {"x-max-priority": 10}
    },
    "normal": {
        "exchange": "normal",
        "routing_key": "normal",
    },
    "low": {
        "exchange": "low",
        "routing_key": "low",
    },
    "agents": {
        "exchange": "agents",
        "routing_key": "agents",
    },
    "skills": {
        "exchange": "skills",
        "routing_key": "skills",
    },
}
```

#### Retry Policy + Backoff

```python
@app.task(
    bind=True,
    name="queue.tasks.execute_agent",
    max_retries=3,
    default_retry_delay=5,
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    acks_late=True,
    reject_on_worker_lost=True   # re-queue if worker dies mid-task
)
def execute_agent(self, agent_type: str, task_dict: dict, session_id: str) -> dict:
    try:
        result = asyncio.run(_async_execute_agent(agent_type, task_dict, session_id))
        return result.model_dump()
    except (TransientError, ConnectionError) as exc:
        raise self.retry(exc=exc)
    except PermanentError as exc:
        # Don't retry permanent failures (e.g. invalid task definition)
        raise
```

#### Dead-Letter Queue Handling

```python
# Tasks exhausting retries go to dead-letter queue
# Celery does not have native DLQ; implement via task failure handler

@task_failure.connect
def on_task_failure(sender, task_id, exception, traceback, **kwargs):
    if sender.request.retries >= sender.max_retries:
        # Move to DLQ table in Postgres
        asyncio.run(dead_letter_store.save(FailedTask(
            task_id=task_id,
            task_name=sender.name,
            args=sender.request.args,
            kwargs=sender.request.kwargs,
            exception=str(exception),
            traceback=traceback,
            failed_at=datetime.utcnow()
        )))
        # Alert the operator
        asyncio.run(agent_monitor.dispatch_alert(MonitorAlert(
            type=AlertType.TASK_FAILED,
            details={"task_id": task_id, "exception": str(exception)}
        )))
```

#### Contracts & Invariants

- Three priority queues: `high` (interactive), `normal` (background), `low` (batch)
- Retry policy: exponential backoff base 5s, max 60s, jitter enabled
- `acks_late=True` — task not acknowledged until completed; re-queued if worker dies mid-task
- `reject_on_worker_lost=True` — task returned to queue if worker process crashes
- Dead-letter: tasks exhausting max retries written to Postgres `failed_tasks` table
- Worker health checked every 30s; `NO_WORKERS` alert if none respond within 5s

#### Implementation Steps

1. Implement `celery_app.py` with full queue configuration
2. Implement three `@app.task` functions: `execute_agent`, `run_skill`, `call_tool`
3. Implement `PriorityRouter.route(task_type, context) → QueuePriority`
4. Implement `DeadLetterMonitor` as background asyncio task
5. Implement `WorkerHealthCheck`: periodic `inspect().ping()` + alert on failure
6. Update `EventLoop._handle_goal_submitted()` to use `execute_agent.apply_async()`
7. Expose worker status in `GET /health`: `{workers: {count: N, queues: {...}}}`

#### Acceptance Criteria

- [ ] High-priority task starts within 500ms when normal queue has 50 pending tasks
- [ ] Task raising exception 3× appears in Postgres `failed_tasks` table (not silently dropped)
- [ ] Worker restart mid-task: task is re-queued and eventually completes (`acks_late` test)
- [ ] `GET /health` reports accurate worker count within 35s of a worker joining/leaving

---

### F5.3 Vector memory + knowledge graph

> **Tag:** Memory · **Week:** 18, Days 86–90

#### Purpose

Two new memory tiers completing the four-tier memory architecture. **Vector memory** (Qdrant) enables semantic similarity search over all past agent outputs, documents, and learnings. The **knowledge graph** (Neo4j) captures entity relationships that plain-text retrieval misses — connecting people, projects, APIs, errors, and fixes into a navigable graph. Together they give the system long-term semantic recall.

#### Inputs

```python
# Vector memory store
MemoryStoreRequest {
    content: str
    type: str           # "agent_output" | "research_finding" | "code_snippet" | "fact"
    metadata: dict      # arbitrary structured metadata
    session_id: str
}

# Knowledge graph
EntityRequest {
    name: str
    type: str           # "Person" | "Library" | "API" | "Error" | "Concept" | "Project"
    properties: dict
    session_id: str
}

RelationRequest {
    from_entity_id: str
    relation_type: str  # "USES" | "CAUSES" | "FIXES" | "DEPENDS_ON" | "AUTHORED_BY"
    to_entity_id: str
    weight: float = 1.0
    properties: dict = {}
}

# Hybrid search
SearchQuery {
    text: str
    top_k: int = 10
    session_id: str
    type_filter: str | None
    min_score: float = 0.5
}
```

#### Outputs

```python
MemoryMatch {
    id: str
    content: str
    score: float        # 0.0–1.0 fused RRF score
    type: str
    metadata: dict
    source_tier: str    # "vector" | "keyword" | "fused"
    created_at: str
}

SubGraph {
    entities: list[Entity]
    relations: list[Relation]
    depth: int
}

Entity  { id: str, name: str, type: str, properties: dict, created_at: str }
Relation { from_id: str, type: str, to_id: str, weight: float, properties: dict }
```

#### Qdrant Collection Schema

```python
# One collection per session; created on first write
collection_config = VectorParams(
    size=1536,                          # text-embedding-3-small dimension
    distance=Distance.COSINE,
    on_disk_payload=True,               # payload stored on disk (memory efficient)
    hnsw_config=HnswConfigDiff(
        m=16,                           # HNSW connections per layer
        ef_construct=100                # higher = better recall, slower index
    )
)

# Payload schema (not enforced by Qdrant, validated in code)
payload_schema = {
    "content": str,
    "type": str,
    "session_id": str,
    "created_at": str,          # ISO 8601
    "agent_id": str | None,
    "task_id": str | None,
    "goal_id": str | None,
}
```

#### Neo4j Schema + Indexes

```cypher
// Constraints (unique per session)
CREATE CONSTRAINT entity_name_session
FOR (e:Entity) REQUIRE (e.name, e.session_id) IS UNIQUE;

// Indexes for fast lookup
CREATE INDEX entity_type FOR (e:Entity) ON (e.type);
CREATE INDEX entity_session FOR (e:Entity) ON (e.session_id);

// Example graph after agent execution:
// (:Project {name: "weather_cli"})
//   -[:USES]-> (:Library {name: "requests"})
//   -[:USES]-> (:API {name: "OpenWeatherMap"})
//   -[:HAS_TEST]-> (:TestSuite {name: "test_weather.py"})
//   -[:AUTHORED_BY]-> (:Agent {name: "CodingAgent", id: "agent_abc"})
```

#### Reciprocal Rank Fusion (RRF)

```python
def reciprocal_rank_fusion(
    result_lists: list[list[MemoryMatch]],
    k: int = 60
) -> list[MemoryMatch]:
    """
    Fuse multiple ranked result lists into a single ranked list.
    Score = sum(1/(k + rank)) across all lists containing the item.
    k=60 is the standard RRF constant that balances precision and recall.
    """
    scores: dict[str, float] = defaultdict(float)
    all_matches: dict[str, MemoryMatch] = {}

    for result_list in result_lists:
        for rank, match in enumerate(result_list):
            scores[match.id] += 1.0 / (k + rank + 1)  # rank is 0-indexed
            all_matches[match.id] = match

    # Sort by fused RRF score descending
    sorted_ids = sorted(scores.keys(), key=lambda id_: scores[id_], reverse=True)

    return [
        MemoryMatch(**all_matches[id_].model_dump(), score=scores[id_])
        for id_ in sorted_ids
    ]
```

#### Contracts & Invariants

- Vector memory: one Qdrant collection per session — session isolation is enforced at collection level
- Keyword search: Postgres full-text index on `session_memory.value` (GIN index on JSONB)
- Hybrid search fuses both sources with RRF — always returns a stable ranked list
- Knowledge graph: entities are soft-deleted (marked `deleted=True`) — never hard-deleted
- Entity extraction runs automatically after every agent `report_result` — no manual trigger needed
- Cross-session search raises `MemoryIsolationError` — never returns another session's data

#### Implementation Steps

1. Configure Qdrant in Docker Compose; implement `VectorMemory` client wrapper (Day 86)
2. Implement `VectorMemory.store()`, `search()`, `delete()` (Day 86)
3. Configure Neo4j in Docker Compose; implement `KnowledgeGraph` driver wrapper (Day 88)
4. Implement `KnowledgeGraph.create_entity()`, `add_relation()`, `query_subgraph()` (Day 88–89)
5. Implement `MemoryRetriever.hybrid_search()` with RRF fusion (Day 90)
6. Implement `EntityExtractor.extract()` using `FAST` model + NER prompt (Day 90)
7. Update `MemoryRouter` to route to all 4 tiers (Day 90)
8. Wire `EntityExtractor` into agent workflow `report_result` node (Day 90)

#### Acceptance Criteria

- [ ] Store 100 documents → semantic search returns correct top-3 for 5 predefined test queries
- [ ] Knowledge graph: create entity + add relation + `query_subgraph` returns correct structure within 50ms
- [ ] Hybrid search returns results within 200ms for 100-document collection
- [ ] Cross-session search (`session_id` mismatch) raises `MemoryIsolationError`

---

### F5.4 OpenTelemetry tracing + metrics

> **Tag:** Observability · **Week:** 19, Days 91–93

#### Purpose

Complete distributed tracing of every agent action, model call, and tool execution. Every operation is a span in a trace, enabling root-cause analysis of failures, latency attribution, and cost tracking per goal. Prometheus metrics give real-time dashboards in Grafana.

#### Auto-Instrumented Libraries

```
FastAPI              → HTTP request spans (method, path, status, duration)
asyncpg              → Postgres query spans (query text, duration)
redis                → Redis command spans (command, key prefix, duration)
httpx                → Outbound HTTP spans (method, url, status)
celery               → Task spans (task name, queue, retry count)
```

#### Custom Span Decorators

```python
# Decorator for agent actions
@trace_agent_action
async def run(self, task: Task) -> AgentResult:
    ...
# Produces span: "agent.run"
# Attributes: agent.id, agent.type, task.id, task.type, cost.usd, duration

# Decorator for model calls
@trace_model_call
async def generate(self, prompt: str, **kwargs) -> ModelResponse:
    ...
# Produces span: "model.generate"
# Attributes: model.name, model.task_type, tokens.in, tokens.out, cost.usd

# Decorator for tool calls
@trace_tool_call
async def execute(self, tool_call: ToolCall) -> ToolResult:
    ...
# Produces span: "tool.execute"
# Attributes: tool.name, tool.scope, exit_code, duration
```

#### Trace Example (one goal execution)

```
Trace: goal_abc123 (total: 47s)
├── span: api.post_task (2ms)
├── span: event_loop.process_event (12ms)
├── span: goal_manager.submit (5ms)
├── span: task_decomposer.decompose (8.2s)
│   ├── span: model.generate (7.9s) [model=claude-3-5-sonnet, cost=$0.0041]
│   └── span: memory.write (48ms)
├── span: celery.execute_agent [ResearchAgent] (18s)
│   ├── span: agent.run (18s)
│   ├── span: reasoning_engine.reason [cot] (3.1s)
│   ├── span: tool.execute [web_search] (2.4s)
│   ├── span: tool.execute [web_search] (1.8s)
│   ├── span: model.generate [synthesis] (4.2s)
│   └── span: memory.store [vector] (210ms)
└── span: celery.execute_agent [CodingAgent] (19s)
    ├── span: agent.run (19s)
    ├── span: tool.execute [file_read] (84ms)
    ├── span: model.generate [write_code] (6.1s) [model=deepseek-coder]
    ├── span: tool.execute [bash] (12s) [pytest]
    └── span: git_tool.commit (340ms)
```

#### Prometheus Metrics

```python
# All metrics with their labels, types, and descriptions

agent_actions_total          Counter   [agent_type, action, status]
model_calls_total            Counter   [model, task_type, status]
model_cost_usd_total         Counter   [model, task_type]
model_tokens_total           Counter   [model, direction]  # direction: in | out
tool_executions_total        Counter   [tool_name, status]
task_duration_seconds        Histogram [agent_type, task_type]
goal_processing_seconds      Histogram [goal_status]
active_agents                Gauge     [session_id, agent_type]
goal_queue_depth             Gauge     []
celery_queue_depth           Gauge     [queue_name]
memory_operations_total      Counter   [tier, operation, status]
vector_search_duration_ms    Histogram []
knowledge_graph_nodes_total  Gauge     [session_id]
```

#### Contracts & Invariants

- Every HTTP request, agent action, model call, and tool call produces a span
- Spans are sampled at 100% in dev, 10% in prod (`OTEL_TRACE_SAMPLE_RATE` env var)
- `model_cost_usd_total` counter must match `CostLedger` sum within 1%
- All metric label values are bounded sets — no high-cardinality labels (e.g., no `session_id` in metrics)
- Trace propagation: `W3C TraceContext` header injected into all outbound HTTP calls

#### Implementation Steps

1. Configure `TracerProvider` with `OTLPSpanExporter` pointing to Jaeger/Tempo
2. Auto-instrument: `FastAPIInstrumentor`, `AsyncPGInstrumentor`, `RedisInstrumentor`
3. Implement `@trace_agent_action`, `@trace_model_call`, `@trace_tool_call` decorators
4. Apply decorators to all Phase 1–4 model calls, tool calls, and agent run methods
5. Define all Prometheus metrics in `observability/metrics.py`
6. Increment metrics at every relevant code point
7. Add `GET /metrics` Prometheus scrape endpoint
8. Build Grafana dashboard JSON and provision via Docker Compose

#### Acceptance Criteria

- [ ] Complete goal execution produces one root trace with correct child spans in Jaeger UI
- [ ] `model_cost_usd_total` counter matches `CostLedger.session_total()` within 1% (automated check)
- [ ] Grafana dashboard loads without errors and displays live data within 30s of metrics emitting
- [ ] Sampling at 10% in prod: approximately 1 in 10 requests produces a complete trace

---

### F5.5 Structured logging + debug console

> **Tag:** Observability · **Week:** 19, Days 94–95

#### Purpose

Every system event is logged as structured JSON — never plain text. The debug console streams those logs in real time to operators with filtering by session, agent, and level. This is the operator's live window into a running system that may be processing goals autonomously for hours.

#### Log Schema

```python
StructuredLog {
    timestamp: str          # ISO 8601 UTC
    level: str              # DEBUG | INFO | WARNING | ERROR | CRITICAL
    event: str              # short snake_case event name, e.g. "agent.run.started"
    service: str            # "ai_os"
    # Context (injected automatically by LogContextMiddleware)
    request_id: str | None
    session_id: str | None
    agent_id: str | None
    task_id: str | None
    goal_id: str | None
    trace_id: str | None    # from OpenTelemetry context
    # Event-specific fields (arbitrary)
    **extra: Any
}
```

#### Log Event Naming Convention

```
# Format: {module}.{action}.{state}
# Examples:
event_loop.goal.requeued
agent.run.started
agent.run.completed
agent.run.failed
model.generate.started
model.generate.completed
tool.execute.pre_log
tool.execute.post_log
tool.execute.blocked          # harm classifier blocked
memory.write.completed
celery.task.enqueued
celery.task.started
celery.task.succeeded
celery.task.failed
git.commit.created
git.push.completed
test_runner.run.completed
browser.navigate.completed
```

#### Debug Console SSE Stream

```python
# Client connection
GET /debug/stream?session_id=sess_abc&level=DEBUG&agent_id=agent_xyz

# SSE event format
event: log
data: {"timestamp": "2025-01-15T10:23:44Z", "level": "INFO",
       "event": "agent.run.started", "agent_id": "agent_xyz",
       "session_id": "sess_abc", "task_id": "task_001"}

event: log
data: {"timestamp": "2025-01-15T10:23:45Z", "level": "DEBUG",
       "event": "tool.execute.pre_log", "tool": "web_search",
       "args_hash": "a3f1c9", "agent_id": "agent_xyz"}

event: heartbeat
data: {"connected_clients": 2, "logs_per_second": 14.3}
```

#### LogSanitizer Patterns (extended from Phase 1)

```python
REDACT_PATTERNS = [
    re.compile(r'sk-[a-zA-Z0-9]{32,}'),          # OpenAI API keys
    re.compile(r'claude-[a-zA-Z0-9\-]{20,}'),    # Anthropic keys (prefix pattern)
    re.compile(r'ghp_[a-zA-Z0-9]{36}'),           # GitHub personal access tokens
    re.compile(r'ghs_[a-zA-Z0-9]{36}'),           # GitHub app tokens
    re.compile(r'xox[baprs]-[0-9a-zA-Z\-]+'),    # Slack tokens
    re.compile(r'(?i)password["\s:=]+[^\s,}"]+'), # passwords in key-value pairs
    re.compile(r'(?i)secret["\s:=]+[^\s,}"]+'),   # secrets in key-value pairs
    re.compile(r'Bearer\s+[a-zA-Z0-9\-._~+/]+=*'), # Bearer tokens
]
```

#### Contracts & Invariants

- All logs are JSON (structlog `JSONRenderer`) — no plain text strings in production
- Log levels: DEBUG (all), INFO (key events), WARNING (recoverable), ERROR (failures), CRITICAL (system down)
- Sensitive data (secret values, PII) never logged — `LogSanitizer` runs on every log record
- Debug console delivers new log entries within 500ms of emission
- Debug console connections are read-only — no commands accepted via SSE stream
- Debug HTML UI is dev-only — requires `DEBUG_UI_ENABLED=true` env var

#### Implementation Steps

1. Update `logging_config.py` with full structlog pipeline including `LogContextMiddleware`
2. Implement `LogContextMiddleware`: inject context vars on every FastAPI request
3. Implement extended `LogSanitizer` with all secret patterns
4. Patch all Phase 1–4 modules: replace `logging.getLogger()` with `structlog.get_logger()`
5. Implement `DebugConsole` with per-client `asyncio.Queue` and SSE endpoint
6. Implement `LogBroadcaster` structlog processor: fan-out to all connected debug console clients
7. Build simple HTML debug UI: `GET /debug` with live log stream and filter controls
8. Write integration test: emit log → debug console client receives within 500ms

#### Acceptance Criteria

- [ ] Every log line is valid JSON parseable into `StructuredLog` schema (automated validation in CI)
- [ ] `Bearer sk-abc123...` in any log payload is replaced with `Bearer [REDACTED]`
- [ ] Debug console shows new log entries within 500ms of emission (measured with timestamps)
- [ ] 100 concurrent debug console connections do not degrade event loop performance by > 5%

---

## 7. Event Loop Architecture

```
                    ┌─────────────────────────────────┐
                    │         ai_os process            │
                    │                                  │
  SIGTERM/SIGINT ──→│  GracefulShutdown                │
                    │        │                         │
  cron schedule ──→ │  CronSource ──→                  │
  HTTP POST ──────→ │  UserEventSource ──→             │
  webhook ────────→ │  WebhookSource ──→  EventQueue   │──→ _process_event()
  redis pubsub ───→ │  PubSubSource ──→               │          │
  Celery callback → │  InternalSource ──→              │          ├─→ GoalManager
                    │                                  │          ├─→ TaskScheduler
                    │  Background tasks:               │          ├─→ Celery.apply_async()
                    │    AgentMonitor                  │          └─→ GoalPersistence.save()
                    │    DeadLetterMonitor             │
                    │    WorkerHealthCheck             │
                    └─────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
             Celery Worker    Celery Worker    Celery Worker
               (agent)          (skill)          (tool)
                    │
                    ▼
             AgentManager.spawn()
                    │
                    ▼
          LangGraph Workflow
          (checkpointed in Redis)
                    │
                    ▼
            ToolExecutor (sandbox)
```

---

## 8. Memory Architecture (All Tiers)

```
Read path (MemoryRouter.get):
  1. Check Tier 1 (Redis working memory) — < 5ms P99
     HIT → return immediately
     MISS ↓
  2. Check Tier 2 (Postgres session memory) — < 20ms P99
     HIT → promote to Tier 1 with TTL → return
     MISS ↓
  3. Hybrid search Tier 3 + Tier 4 via MemoryRetriever
     3a. Vector search (Qdrant) — semantic similarity
     3b. Keyword search (Postgres FTS) — exact terms
     3c. RRF fusion → ranked results
     3d. Knowledge graph subgraph query (Neo4j)
     return fused results

Write path (MemoryRouter.set):
  tier: AUTO →
    TTL < 3600s AND size < 2MB         → Tier 1 (Redis)
    structured data, session-scoped    → Tier 2 (Postgres)
    text content, embeddings needed    → Tier 3 (Qdrant)
    entity/relation data               → Tier 4 (Neo4j)

Tier summary:
  Tier 1  Redis     Working memory   TTL 1h    < 5ms    Volatile
  Tier 2  Postgres  Session memory   No TTL    < 20ms   Durable, structured
  Tier 3  Qdrant    Vector memory    No TTL    < 50ms   Semantic search
  Tier 4  Neo4j     Knowledge graph  No TTL    < 100ms  Entity relationships
```

---

## 9. Observability Stack

```
Docker Compose services (added in Phase 5):

  qdrant:
    image: qdrant/qdrant:v1.9
    ports: ["6333:6333"]      # REST API
    volumes: ["qdrant_data:/qdrant/storage"]

  neo4j:
    image: neo4j:5.20-community
    ports: ["7474:7474", "7687:7687"]
    environment:
      NEO4J_AUTH: neo4j/devpassword
    volumes: ["neo4j_data:/data"]

  celery_worker:
    build: .
    command: celery -A queue.celery_app worker --loglevel=info -Q high,normal,low,agents,skills
    depends_on: [redis, postgres]
    scale: 2                   # start with 2 workers; scale up as needed

  celery_beat:
    build: .
    command: celery -A queue.celery_app beat --loglevel=info
    depends_on: [redis]

  prometheus:
    image: prom/prometheus:v2.53
    ports: ["9090:9090"]
    volumes: ["./observability/prometheus.yml:/etc/prometheus/prometheus.yml"]

  grafana:
    image: grafana/grafana:11.1
    ports: ["3000:3000"]
    volumes:
      - grafana_data:/var/lib/grafana
      - ./observability/dashboards:/etc/grafana/provisioning/dashboards
      - ./observability/datasources:/etc/grafana/provisioning/datasources

  jaeger:
    image: jaegertracing/all-in-one:1.58
    ports: ["16686:16686", "4317:4317"]   # UI + OTLP gRPC
```

### Prometheus scrape config (`observability/prometheus.yml`)

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: "ai_os"
    static_configs:
      - targets: ["app:8000"]
    metrics_path: /metrics

  - job_name: "celery_workers"
    static_configs:
      - targets: ["celery_worker:9808"] # prometheus-celery-exporter

  - job_name: "qdrant"
    static_configs:
      - targets: ["qdrant:6333"]
    metrics_path: /metrics
```

---

## 10. Data Models & Schemas

### New Postgres tables (Phase 5)

```sql
-- Event log (all events processed by event loop)
CREATE TABLE system_events (
    id              UUID PRIMARY KEY,
    type            TEXT        NOT NULL,
    payload         JSONB       NOT NULL,
    source          TEXT        NOT NULL,
    session_id      UUID,
    priority        INTEGER     NOT NULL DEFAULT 5,
    processed_at    TIMESTAMPTZ,
    handler         TEXT,
    result          TEXT,
    duration_ms     INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON system_events (type, created_at DESC);
CREATE INDEX ON system_events (session_id, created_at DESC);

-- Dead-letter queue (tasks that exhausted retries)
CREATE TABLE failed_tasks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         TEXT        NOT NULL UNIQUE,
    task_name       TEXT        NOT NULL,
    args            JSONB       NOT NULL,
    kwargs          JSONB       NOT NULL,
    exception       TEXT        NOT NULL,
    traceback       TEXT,
    retry_count     INTEGER     NOT NULL DEFAULT 0,
    failed_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ,
    resolved_by     TEXT
);
CREATE INDEX ON failed_tasks (task_name, failed_at DESC);

-- Cron schedule registry
CREATE TABLE cron_schedules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schedule_id     TEXT        NOT NULL UNIQUE,
    cron_expression TEXT        NOT NULL,
    goal_description TEXT       NOT NULL,
    priority        INTEGER     NOT NULL DEFAULT 5,
    session_id      UUID,
    enabled         BOOLEAN     NOT NULL DEFAULT TRUE,
    last_triggered_at TIMESTAMPTZ,
    next_trigger_at TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Knowledge graph entity tracking (mirrors Neo4j for SQL queries)
CREATE TABLE kg_entities (
    id              TEXT PRIMARY KEY,    -- Neo4j elementId
    name            TEXT        NOT NULL,
    type            TEXT        NOT NULL,
    session_id      UUID        NOT NULL,
    properties      JSONB       NOT NULL DEFAULT '{}',
    deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON kg_entities (session_id, type);
CREATE INDEX ON kg_entities (name, session_id);
```

### New API endpoints (Phase 5)

```
# Event loop
GET  /runtime/status                Event loop status + uptime + event counts
GET  /runtime/events                Recent system events (last N, filterable)

# Celery queue
GET  /queue/status                  Queue depths + worker count + DLQ depth
GET  /queue/failed                  List failed tasks in dead-letter store
POST /queue/failed/{id}/retry       Manually retry a dead-letter task
POST /queue/failed/{id}/discard     Discard a dead-letter task

# Cron
GET  /schedules                     List all cron schedules
POST /schedules                     Create a new cron schedule
DELETE /schedules/{id}              Delete a cron schedule
POST /schedules/{id}/trigger        Manually trigger a cron schedule

# Memory (new tiers)
POST /memory/search                 Hybrid search across all tiers
GET  /memory/graph/{entity_name}    Get knowledge graph subgraph

# Observability
GET  /metrics                       Prometheus metrics scrape endpoint
GET  /debug/stream                  SSE log stream (debug console)
GET  /debug                         Debug console HTML UI (dev only)
```

---

## 11. Technology Stack Additions

| Component             | Purpose                   | Why added in Phase 5                                 |
| --------------------- | ------------------------- | ---------------------------------------------------- |
| **Celery**            | Distributed task queue    | Offload agent execution from event loop              |
| **APScheduler**       | Cron-based event triggers | Schedule recurring goals                             |
| **Qdrant**            | Vector database           | Semantic search over past work                       |
| **Neo4j**             | Graph database            | Entity relationship knowledge base                   |
| **OpenTelemetry SDK** | Distributed tracing       | Root-cause analysis + cost attribution               |
| **prometheus-client** | Metrics exposition        | Real-time Prometheus/Grafana dashboards              |
| **Jaeger** (or Tempo) | Trace storage + UI        | Trace visualization                                  |
| **Grafana**           | Metrics dashboards        | Operational dashboards                               |
| **structlog**         | Structured JSON logging   | Already partially used in Phase 1; now full adoption |

```toml
# Add to pyproject.toml
celery = {extras = ["redis"], version = "^5.4"}
apscheduler = "^3.10"
qdrant-client = "^1.9"
neo4j = "^5.20"
opentelemetry-sdk = "^1.25"
opentelemetry-instrumentation-fastapi = "^0.46b0"
opentelemetry-instrumentation-asyncpg = "^0.46b0"
opentelemetry-instrumentation-redis = "^0.46b0"
opentelemetry-exporter-otlp-proto-grpc = "^1.25"
prometheus-client = "^0.20"
```

---

## 12. Persistent Runtime Demo

At the end of Week 19, this demo must run end-to-end without human intervention.

### Demo scenario: autonomous research monitor

```
Setup (one-time):
POST /schedules
{
  "cron": "*/2 * * * *",   # every 2 minutes for demo (normally weekly)
  "goal": "Research the latest developments in LLM reasoning techniques and summarize findings",
  "priority": 5,
  "session_id": "sess_demo_persist"
}
```

### Expected autonomous execution (no human involved)

```
T+0:00  CronSource: schedule fires, emits CRON event
T+0:01  EventLoop: receives event, submits goal to GoalManager
        GoalManager: goal_id=goal_persist_001, status: PENDING → ACTIVE
        GoalPersistence: saves goal to Postgres

T+0:02  TaskDecomposer: decomposes goal into 3 tasks:
          task_001: Search recent papers (ResearchAgent)
          task_002: Synthesize findings (ResearchAgent)
          task_003: Write summary report (CodingAgent - writes markdown)

T+0:03  Celery: execute_agent.apply_async(ResearchAgent, task_001, queue="normal")
        Worker 1: picks up task, spawns ResearchAgent

T+0:20  ResearchAgent completes task_001:
          - 5 web searches executed
          - Findings stored in VectorMemory (Qdrant)
          - Entities extracted: ["chain-of-thought", "tree-of-thought", "ReAct", "DSPy"]
          - Knowledge graph updated: 4 new entities + 6 relations

T+0:21  TaskStatusTracker: task_001 → COMPLETED
        TaskScheduler: task_002 now unblocked → emits TaskReady
        Celery: execute_agent.apply_async(ResearchAgent, task_002, queue="normal")

T+0:38  ResearchAgent completes task_002:
          - Hybrid memory search (VectorMemory + KG) used to enrich synthesis
          - Summary stored in VectorMemory

T+0:40  CodingAgent completes task_003:
          - Writes summary.md to workspace
          - FileTool.write("/workspace/reports/2025-01-15_llm_reasoning.md")

T+0:41  GoalManager: all tasks COMPLETED → goal status → COMPLETED
        GoalPersistence: saves final goal state

T+0:41  Metrics updated:
          goal_processing_seconds{status="completed"} += 41.2
          model_cost_usd_total += 0.0312
          active_agents -= 1 (gauge back to 0)

T+2:00  CronSource fires again → next execution begins
```

### Observability after demo run

```
GET /metrics
# HELP model_cost_usd_total Total cost of model API calls in USD
model_cost_usd_total{model="claude-3-5-sonnet",task_type="REASONING"} 0.0187
model_cost_usd_total{model="claude-3-5-haiku",task_type="FAST"} 0.0041
model_cost_usd_total{model="deepseek-coder-v2",task_type="CODING"} 0.0084

GET /memory/search {"text": "chain of thought reasoning", "session_id": "sess_demo_persist"}
# Returns top-3 matches from VectorMemory with scores
{
  "results": [
    {"content": "Chain-of-thought prompting enables step-by-step reasoning...", "score": 0.94},
    {"content": "Tree-of-Thought extends CoT by exploring multiple reasoning paths...", "score": 0.89},
    {"content": "ReAct combines reasoning traces with action execution...", "score": 0.83}
  ]
}

GET /memory/graph/chain-of-thought
{
  "entities": [
    {"name": "chain-of-thought", "type": "Concept"},
    {"name": "tree-of-thought",  "type": "Concept"},
    {"name": "ReAct",            "type": "Concept"},
    {"name": "DSPy",             "type": "Library"}
  ],
  "relations": [
    {"from": "tree-of-thought", "type": "EXTENDS", "to": "chain-of-thought"},
    {"from": "ReAct",           "type": "COMBINES", "to": "chain-of-thought"},
    {"from": "DSPy",            "type": "IMPLEMENTS", "to": "chain-of-thought"}
  ]
}
```

### Phase 5 capability matrix

| Capability                              | Status     | Notes                          |
| --------------------------------------- | ---------- | ------------------------------ |
| Run continuously without human triggers | ✅ Yes     | Persistent event loop          |
| Execute goals on cron schedule          | ✅ Yes     | APScheduler + CronSource       |
| Resume goals after process restart      | ✅ Yes     | GoalPersistence + Postgres     |
| Scale agent execution horizontally      | ✅ Yes     | Celery workers                 |
| Search past work semantically           | ✅ Yes     | Qdrant vector memory           |
| Navigate entity relationships           | ✅ Yes     | Neo4j knowledge graph          |
| Distributed tracing per goal            | ✅ Yes     | OpenTelemetry + Jaeger         |
| Real-time metrics + dashboards          | ✅ Yes     | Prometheus + Grafana           |
| Live debug console                      | ✅ Yes     | SSE log stream                 |
| Learn from own performance              | ⏳ Phase 6 | Self-improvement in Phase 6    |
| Generate new skills autonomously        | ⏳ Phase 6 | Tool/skill creation in Phase 6 |

---

## 13. Risk Register

| Risk                                | Level     | Description                                                                                         | Mitigation                                                                                                                                                             |
| ----------------------------------- | --------- | --------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Event loop blocking on slow handler | 🔴 High   | A slow `_process_event()` handler blocks all subsequent events                                      | All handlers must be `asyncio`-native and non-blocking. Any I/O goes through async drivers. Wrap each handler in `asyncio.wait_for(handler(), timeout=30)`.            |
| Celery + asyncio impedance mismatch | 🔴 High   | Celery tasks are sync; agent code is async — `asyncio.run()` inside task creates nested event loops | Use `asyncio.run()` at top of each Celery task (creates new loop per task). Never share event loop between Celery and FastAPI. Use `nest_asyncio` only as last resort. |
| Qdrant collection proliferation     | 🟡 Medium | One collection per session → thousands of collections in Qdrant                                     | Implement collection TTL: delete collection when session expires (30d default). Add periodic cleanup job.                                                              |
| Neo4j memory with large graphs      | 🟡 Medium | Knowledge graph grows unbounded; Neo4j JVM heap fills                                               | Soft-delete old entities (don't hard-delete). Archive entities older than 90 days to Postgres. Monitor `kg_entities` count per session.                                |
| structlog fan-out performance       | 🟡 Medium | Pushing every log record to N debug console clients via asyncio queues adds latency                 | Cap per-client queue at 500 records. Drop oldest on overflow (emit `queue_overflow` warning). Cap total debug clients at 10.                                           |
| RRF fusion with empty result set    | 🟡 Medium | If Qdrant or Postgres FTS returns empty, RRF returns empty even if other source has results         | `hybrid_search()` returns union of both sources even if one is empty. `min_score` filter applied after fusion, not before.                                             |
| APScheduler drift                   | 🟢 Low    | Cron jobs drift over time in long-running processes                                                 | Use `AsyncIOScheduler` with `misfire_grace_time=60` — if job missed by < 60s, run immediately. Log all misfires.                                                       |

---

## 14. Definition of Done

Phase 5 is complete when **all ten** conditions below are true:

- [ ] All 17 acceptance criteria pass in CI (`pytest -m acceptance -k phase5`)
- [ ] Persistent demo: cron goal triggers automatically, executes without human intervention, completes
- [ ] Restart test: kill process during active goal → restart → goal resumes within 10s
- [ ] Celery: high-priority task starts within 500ms with 50 normal tasks queued
- [ ] Memory: semantic search returns correct top-3 for 5 test queries from 100-document collection
- [ ] Tracing: one complete goal produces a root trace with correct child spans in Jaeger
- [ ] Metrics: `model_cost_usd_total` matches `CostLedger` within 1% over 20 model calls
- [ ] Debug console: log entries appear within 500ms; secret values are redacted
- [ ] Grafana dashboard loads with live data; no missing panel errors
- [ ] Test coverage ≥ 80% across all Phase 5 modules (`runtime/`, `queue/`, `memory/` extensions, `observability/`)

> When all ten conditions above are true, Phase 5 is complete and **Phase 6: Self-Improvement** can begin.

---

_Cognitive AI OS — Phase 5 Persistent Runtime · Detailed implementation plan_
