# Phase 5: Persistent Runtime — Detailed Implementation Plan

## Week 16: Persistent event loop + goal tracking

### Day 76: GoalPersistence layer implementation
- [ ] Implement `GoalPersistence.load_pending(session_id=None) → list[Goal]`
  - Query Postgres `goals` table: `WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED')`
  - Deserialize to `Goal` objects
  - Re-enqueue into `GoalManager` priority queue
- [ ] Implement `GoalPersistence.save(goal: Goal) → None`: upsert to `goals` table on every status change
- [ ] Implement `GoalPersistence.load_task_graphs(goal_ids) → dict[UUID, TaskGraph]`
  - Load in-progress `TaskGraph` objects for active goals
  - Re-enqueue incomplete `Task` objects to `TaskScheduler`
- [ ] Write unit tests: 3 pending goals persisted → process kill → restart → all 3 re-enqueued correctly

### Days 77-78: EventLoop core implementation
- [ ] Define `SystemEvent` dataclass with fields: id, type, payload, source, session_id, created_at, priority
- [ ] Implement `EventLoop` as a long-running `asyncio` coroutine with `_startup()`, `_process_event(event)`, and `_shutdown()` methods
- [ ] Implement `_startup()`: connect to Postgres, Redis, Qdrant, Neo4j; load pending goals; start EventSources; start AgentMonitor
- [ ] Implement `_process_event(event)`: route by `EventType` to handler methods; log every event with structured context
- [ ] Write tests: idle loop consumes < 1% CPU over 30s; pending goal re-enqueued after restart

### Day 79: EventSources implementation
- [ ] Implement `CronSource`:
  - Load cron schedules from `config/schedules.yaml`
  - Use `APScheduler AsyncIOScheduler` to emit `CRON` events on schedule
  - Emit `SystemEvent(type=EventType.CRON, payload={"schedule_id": ..., "goal": ...})`
- [ ] Implement `WebhookSource`:
  - FastAPI route: `POST /webhooks/{source_name}`
  - Validate HMAC signature if `WEBHOOK_SECRET` configured for source
  - Emit `SystemEvent(type=EventType.WEBHOOK, payload=request.json())`
- [ ] Implement `PubSubSource`:
  - Subscribe to Redis pub/sub channel `ai_os:events:{env}`
  - Parse JSON messages → emit `SystemEvent`
- [ ] Write tests: cron event fires within 5s of scheduled time; webhook validates HMAC correctly

### Day 80: GracefulShutdown handler implementation
- [ ] Install `signal.signal(SIGTERM, handler)` and `signal.signal(SIGINT, handler)` in main process
- [ ] On signal received:
  - Set `EventLoop._running = False`
  - Wait for current `_process_event` to complete (max 30s)
  - Call `AgentManager.checkpoint_all()` for all active agents
  - Call `GoalPersistence.save_all()` for all in-progress goals
  - Flush all pending log records
  - Exit with code 0
- [ ] Implement `EventLoop.restart_from_checkpoint()`: re-load goals + agent states after restart
- [ ] Write tests: SIGTERM during goal processing → goal status is `ACTIVE` after restart (not `PENDING`)

## Week 17: Distributed task queue (Celery + Redis)

### Days 81-82: Celery app + task definitions
- [ ] Implement `celery_app.py` with configuration for broker_url, result_backend, task routing
- [ ] Define three priority queues: high, normal, low
- [ ] Implement `@app.task` for:
  - `execute_agent(agent_type, task_dict, session_id) → AgentResult`
  - `run_skill(skill_name, version, inputs, session_id) → SkillResult`
  - `call_tool(tool_name, args, agent_id, session_id) → ToolResult`
- [ ] Write unit tests: task routes to correct queue; `acks_late=True` confirmed

### Day 83: PriorityRouter + retry policy implementation
- [ ] Implement `PriorityRouter.route(task_type: str, context: dict) → str` with priority mapping
- [ ] Implement retry policy with exponential backoff, jitter, and max retries
- [ ] Write tests: task failing 3× appears in dead-letter queue; retry delays are exponential

### Day 84: DeadLetterMonitor + WorkerHealthCheck implementation
- [ ] Implement `DeadLetterMonitor` as background `asyncio.Task`:
  - Poll Celery `failed` state results every 60s
  - Create `MonitorAlert(type=AlertType.TASK_FAILED)` → dispatch to `AgentMonitor`
  - Store failed task details in Postgres `failed_tasks` table
- [ ] Implement `WorkerHealthCheck`:
  - `celery inspect ping` every 30s via `app.control.inspect().ping()`
  - If no workers respond within 5s: emit `MonitorAlert(type=AlertType.NO_WORKERS)`
  - Expose worker count in `GET /health` response
- [ ] Write tests: all workers down → `NO_WORKERS` alert within 35s; failed task logged in Postgres

### Day 85: EventLoop → Celery integration
- [ ] Update `EventLoop._handle_goal_submitted()`:
  - Instead of calling `AgentManager.spawn()` directly: `execute_agent.apply_async(args=[...], queue="normal")`
- [ ] Update `EventLoop._handle_task_complete()`:
  - Called by Celery task completion callback
  - Updates `TaskStatusTracker`, triggers next batch via `TaskScheduler`
- [ ] Implement Celery task result callback:
  ```python
  @task_success.connect
  def on_task_success(result, **kwargs):
      asyncio.run(event_loop.emit(SystemEvent(
          type=EventType.TASK_COMPLETE,
          payload={"result": result}
      )))
  ```
- [ ] Integration test: submit goal → event loop picks up → dispatches to Celery → worker executes → result returned to loop

## Week 18: Vector memory + knowledge graph

### Days 86-87: VectorMemory (Qdrant) implementation
- [ ] Install and configure Qdrant via Docker Compose
- [ ] Implement `VectorMemory`:
  - One Qdrant collection per session: `session_{session_id}` (created on first use)
  - Vector dimension: 1536 (text-embedding-3-small) or 768 (nomic-embed-text for local)
- [ ] Implement `VectorMemory.store(content, type, metadata, session_id) → str`
- [ ] Implement `VectorMemory.search(query, top_k=5, filters=None, session_id=None) → list[MemoryMatch]`
- [ ] Implement `VectorMemory.delete(point_id, session_id) → None`
- [ ] Write tests: store 100 docs → search returns correct top-3 for 5 test queries; cross-session isolation

### Days 88-89: KnowledgeGraph (Neo4j) implementation
- [ ] Install and configure Neo4j via Docker Compose (community edition)
- [ ] Implement `KnowledgeGraph` using `neo4j` async Python driver
- [ ] Implement `KnowledgeGraph.create_entity(name, type, properties, session_id) → str`
- [ ] Implement `KnowledgeGraph.add_relation(from_id, relation_type, to_id, weight=1.0) → None`
- [ ] Implement `KnowledgeGraph.query_subgraph(entity_name, depth=2, session_id=None) → SubGraph`
- [ ] Write tests: entity creation + relation + subgraph query returns correct structure; cross-session isolation

### Day 90: MemoryRetriever + EntityExtractor + MemoryRouter update
- [ ] Implement `MemoryRetriever.hybrid_search(query, session_id, top_k=10) → list[MemoryMatch]`:
  - Run vector search (Qdrant) in parallel with keyword search (Postgres full-text)
  - Fuse results using Reciprocal Rank Fusion (RRF)
- [ ] Implement `EntityExtractor.extract(text, session_id) → list[Entity]`:
  - Call `FAST` model with NER prompt: extract `(entity_name, entity_type)` pairs
  - Auto-populate `KnowledgeGraph` with extracted entities and inferred relations
- [ ] Update `MemoryRouter` to route to all 4 tiers:
  - Tier 1 (Redis): TTL < 3600s, size < 2MB → working memory
  - Tier 2 (Postgres): structured facts, session data → session memory
  - Tier 3 (Qdrant): text content, embeddings → vector memory
  - Tier 4 (Neo4j): entity relations → knowledge graph
- [ ] Wire `EntityExtractor` into agent `report_result` node: extract entities from all agent outputs

## Week 19: Observability + debug console + integration

### Days 91-92: OpenTelemetry tracing + Prometheus metrics
- [ ] Configure OpenTelemetry SDK with TracerProvider, BatchSpanProcessor, OTLPSpanExporter
- [ ] Auto-instrument FastAPI, AsyncPG, Redis
- [ ] Implement custom span decorators:
  - `@trace_agent_action`
  - `@trace_model_call`
  - `@trace_tool_call`
- [ ] Implement Prometheus metrics:
  - `agent_actions_total`
  - `model_cost_usd_total`
  - `task_duration_seconds`
  - `active_agents_gauge`
  - `goal_queue_depth`
- [ ] Add `GET /metrics` endpoint for Prometheus scraping
- [ ] Write tests: complete goal execution produces root trace with correct child spans; `model_cost_usd_total` matches cost ledger within 1%

### Day 93: Grafana dashboard setup
- [ ] Add Grafana to Docker Compose with provisioned datasources (Prometheus + Jaeger/Tempo)
- [ ] Create pre-built dashboard JSON with panels:
  - Cost panel: `rate(model_cost_usd_total[5m])`
  - Latency panel: `histogram_quantile(0.99, task_duration_seconds_bucket)`
  - Error rate panel: `rate(agent_actions_total{status="failed"}[5m])`
  - Active agents panel: `active_agents` gauge
  - Queue depth panel: `goal_queue_depth`
  - Trace explorer: Jaeger UI link from Grafana
- [ ] Store dashboard JSON in `observability/dashboards/ai_os_overview.json`
- [ ] Write test: Grafana dashboard JSON is valid (parseable by `grafanalib`)

### Days 94-95: Structured logging + debug console + full integration

#### Day 94 — Structured logging:
- [ ] Update `logging_config.py` with full structlog configuration:
  - Processors: merge_contextvars, add_log_level, TimeStamper, LogSanitizer, JSONRenderer
- [ ] Implement `LogContextMiddleware`: inject `session_id`, `request_id` into structlog contextvars on every request
- [ ] Patch all Phase 1–4 modules to use `structlog.get_logger()` instead of `logging.getLogger()`
- [ ] Write test: every log line is valid JSON; secret value in payload is replaced with `[REDACTED]`

#### Day 95 — Debug console + full integration:
- [ ] Implement `DebugConsole`:
  - `GET /debug/stream?session_id=&level=&agent_id=` → SSE stream of filtered log events
  - Internal: `asyncio.Queue` per connected client; structlog processor pushes to queues
  - Filter by `session_id`, `level` (DEBUG/INFO/WARNING/ERROR), `agent_id`
- [ ] Implement simple HTML debug UI at `GET /debug`:
  - Plain HTML + JavaScript; connects to `/debug/stream`
  - Displays live log entries in scrolling list
  - Filter controls for level and session
- [ ] Integration test: submit cron goal → event loop processes → agents execute → traces visible in Jaeger → metrics updated in Prometheus → logs visible in debug console
- [ ] Run all 17 acceptance tests: `pytest -m acceptance -k phase5`

## Acceptance Criteria Tracking

### F5.1 Persistent event loop + goal tracking
- [ ] Process restart with 3 pending goals: all 3 re-enqueued within 10s of startup
- [ ] Idle loop consumes < 1% CPU over a 60s observation window (profiled with `py-spy`)
- [ ] Cron goal triggers within 5s of scheduled time (tested with 1-minute cron)
- [ ] SIGTERM during active goal processing: goal status is `ACTIVE` after restart (not `PENDING` or lost)

### F5.2 Distributed task queue (Celery + Redis)
- [ ] High-priority task starts within 500ms when normal queue has 50 pending tasks
- [ ] Task raising exception 3× appears in Postgres `failed_tasks` table (not silently dropped)
- [ ] Worker restart mid-task: task is re-queued and eventually completes (`acks_late` test)
- [ ] `GET /health` reports accurate worker count within 35s of a worker joining/leaving

### F5.3 Vector memory + knowledge graph
- [ ] Store 100 documents → semantic search returns correct top-3 for 5 predefined test queries
- [ ] Knowledge graph: create entity + add relation + `query_subgraph` returns correct structure within 50ms
- [ ] Hybrid search returns results within 200ms for 100-document collection
- [ ] Cross-session search (`session_id` mismatch) raises `MemoryIsolationError`

### F5.4 OpenTelemetry tracing + metrics
- [ ] Complete goal execution produces one root trace with correct child spans in Jaeger UI
- [ ] `model_cost_usd_total` counter matches `CostLedger.session_total()` within 1% (automated check)
- [ ] Grafana dashboard loads without errors and displays live data within 30s of metrics emitting
- [ ] Sampling at 10% in prod: approximately 1 in 10 requests produces a complete trace

### F5.5 Structured logging + debug console
- [ ] All logs are JSON (structlog `JSONRenderer`) — no plain text strings in production
- [ ] Debug console delivers new log entries within 500ms of emission
- [ ] Sensitive data (secret values, PII) never logged — `LogSanitizer` runs on every log record
- [ ] Debug console connections are read-only — no commands accepted via SSE stream