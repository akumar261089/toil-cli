# Phase 5: Persistent Runtime — Detailed Implementation Plan

## Week 16: Persistent event loop + goal tracking

### Day 76: GoalPersistence layer implementation
- [x] Implement `GoalPersistence.load_pending(session_id=None) → list[Goal]`
  - Query Postgres `goals` table: `WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED')`
  - Deserialize to `Goal` objects
  - Re-enqueue into `GoalManager` priority queue
- [x] Implement `GoalPersistence.save(goal: Goal) → None`: upsert to `goals` table on every status change
- [x] Implement `GoalPersistence.load_task_graphs(goal_ids) → dict[UUID, TaskGraph]`
  - Load in-progress `TaskGraph` objects for active goals
  - Re-enqueue incomplete `Task` objects to `TaskScheduler`
- [x] Write unit tests: 3 pending goals persisted → process kill → restart → all 3 re-enqueued correctly

### Days 77-78: EventLoop core implementation
- [x] Define `SystemEvent` dataclass with fields: id, type, payload, source, session_id, created_at, priority
- [x] Implement `EventLoop` as a long-running `asyncio` coroutine with `_startup()`, `_process_event(event)`, and `_shutdown()` methods
- [x] Implement `_startup()`: connect to Postgres, Redis, Qdrant, Neo4j; load pending goals; start EventSources; start AgentMonitor
- [x] Implement `_process_event(event)`: route by `EventType` to handler methods; log every event with structured context
- [x] Write tests: idle loop consumes < 1% CPU over 30s; pending goal re-enqueued after restart

### Day 79: EventSources implementation
- [x] Implement `CronSource`:
  - Load cron schedules from `config/schedules.yaml`
  - Use `APScheduler AsyncIOScheduler` to emit `CRON` events on schedule
  - Emit `SystemEvent(type=EventType.CRON, payload={"schedule_id": ..., "goal": ...})`
- [x] Implement `WebhookSource`:
  - FastAPI route: `POST /webhooks/{source_name}`
  - Validate HMAC signature if `WEBHOOK_SECRET` configured for source
  - Emit `SystemEvent(type=EventType.WEBHOOK, payload=request.json())`
- [x] Implement `PubSubSource`:
  - Subscribe to Redis pub/sub channel `ai_os:events:{env}`
  - Parse JSON messages → emit `SystemEvent`
- [x] Write tests: cron event fires within 5s of scheduled time; webhook validates HMAC correctly

### Day 80: GracefulShutdown handler implementation
- [x] Install `signal.signal(SIGTERM, handler)` and `signal.signal(SIGINT, handler)` in main process
- [x] On signal received:
  - Set `EventLoop._running = False`
  - Wait for current `_process_event` to complete (max 30s)
  - Call `AgentManager.checkpoint_all()` for all active agents
  - Call `GoalPersistence.save_all()` for all in-progress goals
  - Flush all pending log records
  - Exit with code 0
- [x] Implement `EventLoop.restart_from_checkpoint()`: re-load goals + agent states after restart
- [x] Write tests: SIGTERM during goal processing → goal status is `ACTIVE` after restart (not `PENDING`)

## Week 17: Distributed task queue (Celery + Redis)

### Days 81-82: Celery app + task definitions
- [x] Implement `celery_app.py` with configuration for broker_url, result_backend, task routing
- [x] Define three priority queues: high, normal, low
- [x] Implement `@app.task` for:
  - `execute_agent(agent_type, task_dict, session_id) → AgentResult`
  - `run_skill(skill_name, version, inputs, session_id) → SkillResult`
  - `call_tool(tool_name, args, agent_id, session_id) → ToolResult`
- [x] Write unit tests: task routes to correct queue; `acks_late=True` confirmed

### Day 83: PriorityRouter + retry policy implementation
- [x] Implement `PriorityRouter.route(task_type: str, context: dict) → str` with priority mapping
- [x] Implement retry policy with exponential backoff, jitter, and max retries
- [x] Write tests: task failing 3× appears in dead-letter queue; retry delays are exponential

### Day 84: DeadLetterMonitor + WorkerHealthCheck implementation
- [x] Implement `DeadLetterMonitor` as background `asyncio.Task`:
  - Poll Celery `failed` state results every 60s
  - Create `MonitorAlert(type=AlertType.TASK_FAILED)` → dispatch to `AgentMonitor`
  - Store failed task details in Postgres `failed_tasks` table
- [x] Implement `WorkerHealthCheck`:
  - `celery inspect ping` every 30s via `app.control.inspect().ping()`
  - If no workers respond within 5s: emit `MonitorAlert(type=AlertType.NO_WORKERS)`
  - Expose worker count in `GET /health` response
- [x] Write tests: all workers down → `NO_WORKERS` alert within 35s; failed task logged in Postgres

### Day 85: EventLoop → Celery integration
- [x] Update `EventLoop._handle_goal_submitted()`:
  - Instead of calling `AgentManager.spawn()` directly: `execute_agent.apply_async(args=[...], queue="normal")`
- [x] Update `EventLoop._handle_task_complete()`:
  - Called by Celery task completion callback
  - Updates `TaskStatusTracker`, triggers next batch via `TaskScheduler`
- [x] Implement Celery task result callback:
  ```python
  @task_success.connect
  def on_task_success(result, **kwargs):
      asyncio.run(event_loop.emit(SystemEvent(
          type=EventType.TASK_COMPLETE,
          payload={"result": result}
      )))
  ```
- [x] Integration test: submit goal → event loop picks up → dispatches to Celery → worker executes → result returned to loop

## Week 18: Vector memory + knowledge graph

### Days 86-87: VectorMemory (Qdrant) implementation
- [x] Install and configure Qdrant via Docker Compose
- [x] Implement `VectorMemory`:
  - One Qdrant collection per session: `session_{session_id}` (created on first use)
  - Vector dimension: 1536 (text-embedding-3-small) or 768 (nomic-embed-text for local)
- [x] Implement `VectorMemory.store(content, type, metadata, session_id) → str`
- [x] Implement `VectorMemory.search(query, top_k=5, filters=None, session_id=None) → list[MemoryMatch]`
- [x] Implement `VectorMemory.delete(point_id, session_id) → None`
- [x] Write tests: store 100 docs → search returns correct top-3 for 5 test queries; cross-session isolation

### Days 88-89: KnowledgeGraph (Neo4j) implementation
- [x] Install and configure Neo4j via Docker Compose (community edition)
- [x] Implement `KnowledgeGraph` using `neo4j` async Python driver
- [x] Implement `KnowledgeGraph.create_entity(name, type, properties, session_id) → str`
- [x] Implement `KnowledgeGraph.add_relation(from_id, relation_type, to_id, weight=1.0) → None`
- [x] Implement `KnowledgeGraph.query_subgraph(entity_name, depth=2, session_id=None) → SubGraph`
- [x] Write tests: entity creation + relation + subgraph query returns correct structure; cross-session isolation

### Day 90: MemoryRetriever + EntityExtractor + MemoryRouter update
- [x] Implement `MemoryRetriever.hybrid_search(query, session_id, top_k=10) → list[MemoryMatch]`:
  - Run vector search (Qdrant) in parallel with keyword search (Postgres full-text)
  - Fuse results using Reciprocal Rank Fusion (RRF)
- [x] Implement `EntityExtractor.extract(text, session_id) → list[Entity]`:
  - Call `FAST` model with NER prompt: extract `(entity_name, entity_type)` pairs
  - Auto-populate `KnowledgeGraph` with extracted entities and inferred relations
- [x] Update `MemoryRouter` to route to all 4 tiers:
  - Tier 1 (Redis): TTL < 3600s, size < 2MB → working memory
  - Tier 2 (Postgres): structured facts, session data → session memory
  - Tier 3 (Qdrant): text content, embeddings → vector memory
  - Tier 4 (Neo4j): entity relations → knowledge graph
- [x] Wire `EntityExtractor` into agent `report_result` node: extract entities from all agent outputs

## Week 19: Observability + debug console + integration

### Days 91-92: OpenTelemetry tracing + Prometheus metrics
- [x] Configure OpenTelemetry SDK with TracerProvider, BatchSpanProcessor, OTLPSpanExporter
- [x] Auto-instrument FastAPI, AsyncPG, Redis
- [x] Implement custom span decorators:
  - `@trace_agent_action`
  - `@trace_model_call`
  - `@trace_tool_call`
- [x] Implement Prometheus metrics:
  - `agent_actions_total`
  - `model_cost_usd_total`
  - `task_duration_seconds`
  - `active_agents_gauge`
  - `goal_queue_depth`
- [x] Add `GET /metrics` endpoint for Prometheus scraping
- [x] Write tests: complete goal execution produces root trace with correct child spans; `model_cost_usd_total` matches cost ledger within 1%

### Day 93: Grafana dashboard setup
- [x] Add Grafana to Docker Compose with provisioned datasources (Prometheus + Jaeger/Tempo)
- [x] Create pre-built dashboard JSON with panels:
  - Cost panel: `rate(model_cost_usd_total[5m])`
  - Latency panel: `histogram_quantile(0.99, task_duration_seconds_bucket)`
  - Error rate panel: `rate(agent_actions_total{status="failed"}[5m])`
  - Active agents panel: `active_agents` gauge
  - Queue depth panel: `goal_queue_depth`
  - Trace explorer: Jaeger UI link from Grafana
- [x] Store dashboard JSON in `observability/dashboards/ai_os_overview.json`
- [x] Write test: Grafana dashboard JSON is valid (parseable by `grafanalib`)

### Days 94-95: Structured logging + debug console + full integration

#### Day 94 — Structured logging:
- [x] Update `logging_config.py` with full structlog configuration:
  - Processors: merge_contextvars, add_log_level, TimeStamper, LogSanitizer, JSONRenderer
- [x] Implement `LogContextMiddleware`: inject `session_id`, `request_id` into structlog contextvars on every request
- [x] Patch all Phase 1–4 modules to use `structlog.get_logger()` instead of `logging.getLogger()`
- [x] Write test: every log line is valid JSON; secret value in payload is replaced with `[REDACTED]`

#### Day 95 — Debug console + full integration:
- [x] Implement `DebugConsole`:
  - `GET /debug/stream?session_id=&level=&agent_id=` → SSE stream of filtered log events
  - Internal: `asyncio.Queue` per connected client; structlog processor pushes to queues
  - Filter by `session_id`, `level` (DEBUG/INFO/WARNING/ERROR), `agent_id`
- [x] Implement simple HTML debug UI at `GET /debug`:
  - Plain HTML + JavaScript; connects to `/debug/stream`
  - Displays live log entries in scrolling list
  - Filter controls for level and session
- [x] Integration test: submit cron goal → event loop processes → agents execute → traces visible in Jaeger → metrics updated in Prometheus → logs visible in debug console
- [x] Run all 17 acceptance tests: `pytest -m acceptance -k phase5`

## Acceptance Criteria Tracking

### F5.1 Persistent event loop + goal tracking
- [x] Process restart with 3 pending goals: all 3 re-enqueued within 10s of startup
- [x] Idle loop consumes < 1% CPU over a 60s observation window (profiled with `py-spy`)
- [x] Cron goal triggers within 5s of scheduled time (tested with 1-minute cron)
- [x] SIGTERM during active goal processing: goal status is `ACTIVE` after restart (not `PENDING` or lost)

### F5.2 Distributed task queue (Celery + Redis)
- [x] High-priority task starts within 500ms when normal queue has 50 pending tasks
- [x] Task raising exception 3× appears in Postgres `failed_tasks` table (not silently dropped)
- [x] Worker restart mid-task: task is re-queued and eventually completes (`acks_late` test)
- [x] `GET /health` reports accurate worker count within 35s of a worker joining/leaving

### F5.3 Vector memory + knowledge graph
- [x] Store 100 documents → semantic search returns correct top-3 for 5 predefined test queries
- [x] Knowledge graph: create entity + add relation + `query_subgraph` returns correct structure within 50ms
- [x] Hybrid search returns results within 200ms for 100-document collection
- [x] Cross-session search (`session_id` mismatch) raises `MemoryIsolationError`

### F5.4 OpenTelemetry tracing + metrics
- [x] Complete goal execution produces one root trace with correct child spans in Jaeger UI
- [x] `model_cost_usd_total` counter matches `CostLedger.session_total()` within 1% (automated check)
- [x] Grafana dashboard loads without errors and displays live data within 30s of metrics emitting
- [x] Sampling at 10% in prod: approximately 1 in 10 requests produces a complete trace

### F5.5 Structured logging + debug console
- [x] All logs are JSON (structlog `JSONRenderer`) — no plain text strings in production
- [x] Debug console delivers new log entries within 500ms of emission
- [x] Sensitive data (secret values, PII) never logged — `LogSanitizer` runs on every log record
- [x] Debug console connections are read-only — no commands accepted via SSE stream