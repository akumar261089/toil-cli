# Phase 6: Self-Improvement — Detailed Implementation Plan

## Executive Summary
Phase 6 closes the outermost loop. Where Phases 1–5 built a capable, persistent, observable system, Phase 6 makes it compound — it learns from every execution, improves its own skills, generates tools it's missing, and surfaces systemic weaknesses for human review.

At the end of Week 24, the system can:
- Analyze every completed goal execution and attribute failures to root causes
- Automatically distill high-performing reasoning traces into improved skill prompts via DSPy
- Detect recurring tool gaps and generate, test, and register new tools at runtime
- Consolidate learnings into long-term memory and the knowledge graph nightly
- Produce weekly meta-reflection reports identifying systemic issues and proposing fixes

The system becomes adaptive — it gets measurably better at its own tasks over time.

## What Phase 5 Must Have Delivered
Before starting Phase 6, verify all Phase 5 acceptance criteria pass:
- `event_loop`: Persists goals on restart; cron triggers; SIGTERM graceful shutdown
- `celery_queue`: 3 priority queues; retry with backoff; dead-letter to Postgres
- `vector_memory`: Qdrant store + hybrid search; session isolation
- `knowledge_graph`: Neo4j entity + relation; subgraph query
- `opentelemetry`: Root trace per goal; Prometheus metrics scraping
- `debug_console`: SSE log stream; secret redaction

## Build Order
```
   1. [DONE] EvalStore + EvalHarness          ← evaluation infrastructure used by all Phase 6 features
        ↓
   2. [DONE] PerfAnalyzer                     ← analyzes completed goals; produces PerformanceReports
        ↓
   3. [DONE] SkillOptimizer                   ← uses PerfAnalyzer output + EvalHarness; requires DSPy
        ↓
   4. [DONE] GapDetector + ToolGenerator      ← uses PerfAnalyzer output; generates + registers tools
        ↓
5. KnowledgeUpdater                 ← uses execution traces; updates VectorMemory + KG
        ↓
6. SelfReflection + MetaLearningLoop ← last: weekly review of all above; closes outer loop
```

## Repository Changes
```
ai_os/
├── core/                            # Phase 1–4 (unchanged)
├── cognitive/                       # Phase 2 (unchanged)
├── planning/                        # Phase 2 (unchanged)
├── agents/                          # Phase 3–4 (unchanged)
├── sandbox/                         # Phase 4 (unchanged)
├── tools/                           # Phase 4 (unchanged)
├── runtime/                         # Phase 5 (unchanged)
├── queue/                           # Phase 5 (unchanged)
├── memory/                          # Phase 5 (unchanged)
├── observability/                   # Phase 5 (unchanged)
│
├── improvement/                     # NEW in Phase 6
│   ├── eval_store.py                # EvalStore: persist + query eval results
│   ├── eval_harness.py              # EvalHarness: run skill on test set + score
│   ├── perf_analyzer.py             # PerfAnalyzer: trace → PerformanceReport
│   ├── root_cause.py                # RootCauseClassifier: pattern → cause category
│   ├── skill_optimizer.py           # SkillOptimizer: DSPy-based prompt optimization
│   ├── ab_router.py                 # ABRouter: 50/50 split between skill versions
│   ├── promotion_job.py             # PromotionJob: compare scores → promote/rollback
│   ├── gap_detector.py              # GapDetector: cluster PerformanceReport suggestions
│   ├── tool_generator.py            # ToolGenerator: LLM → Tool implementation
│   ├── tool_tester.py               # ToolTester: auto-generate tests + run in sandbox
│   ├── tool_validator.py            # ToolValidator: schema + ABC compliance check
│   ├── knowledge_updater.py         # KnowledgeUpdater: nightly batch consolidation
│   ├── fact_extractor.py            # FactExtractor: LLM NER → (entity, rel, entity) triples
│   ├── belief_reviser.py            # BeliefReviser: contradiction detection + resolution
│   ├── self_reflection.py           # SelfReflection: weekly meta-analysis
│   └── proposal_queue.py           # ProposalQueue: drafts awaiting human approval
│
├── skills/
│   └── catalog/                     # NEW skills added by ToolGenerator go here
│       └── generated/               # auto-generated skills (versioned, auditable)
│
├── tools/
│   └── generated/                   # NEW tools generated at runtime go here
│       └── __init__.py             # auto-registered generated tools
│
├── config/
│   ├── improvement.yaml             # NEW: self-improvement thresholds + schedules
│   └── eval_sets/                   # NEW: held-out eval sets for each skill
│       ├── analyze_code_eval.jsonl
│       ├── summarize_document_eval.jsonl
│       └── debug_error_eval.jsonl
│
├── prompts/
│   └── improvement/                 # NEW
│       ├── perf_analyze.yaml
│       ├── root_cause.yaml
│       ├── gap_detect.yaml
│       ├── tool_generate.yaml
│       ├── fact_extract.yaml
│       ├── belief_revise.yaml
│       └── meta_reflect.yaml
│
└── tests/
    ├── test_perf_analyzer.py        # NEW
    ├── test_skill_optimizer.py      # NEW
    ├── test_tool_generator.py       # NEW
    ├── test_knowledge_updater.py    # NEW
    └── test_self_reflection.py     # NEW
```

## Week-by-Week Plan

### Week 20 — Performance analyzer
> Days 96–100. Build the observation foundation: measure what happened, attribute why it went wrong.

#### Day 96: EvalStore + evaluation infrastructure
1. Define `EvalRecord` dataclass
2. Implement `EvalStore`:
   - `save(record: EvalRecord) → None`: upsert to Postgres `eval_records` table
   - `query(skill_name, version=None, since=None, limit=100) → list[EvalRecord]`
   - `get_baseline(skill_name, version) → float`: average score over last 50 records
   - `get_recent_failures(skill_name, n=20) → list[EvalRecord]`: score < 0.5
3. Implement `EvalHarness.run(skill_name, version, eval_set_path) → EvalSummary`:
   - Load eval set from `.jsonl` file: `{inputs: {...}, expected_outputs: {...}}`
   - Run skill on each input via `SkillInvoker`
   - Score each output (see scoring methods below)
   - Persist each `EvalRecord` to `EvalStore`
   - Return `EvalSummary {skill_name, version, score_mean, score_std, n_samples, duration_ms}`

#### Scoring Methods
- `exact_match`: 1.0 if values match exactly, 0.0 otherwise
- `schema_match`: 1.0 if all required fields present and types correct, else fraction correct
- `llm_judge`: Use FAST model to score quality 0.0-1.0 based on criteria

#### Days 97–98: PerfAnalyzer
1. Define `PerformanceReport` dataclass with `WeakStep`, `RootCause`, `Improvement`
2. Implement `PerfAnalyzer.analyze(completed_goal: CompletedGoal) → PerformanceReport`:
   - Load full execution trace from `reasoning_traces` + `agent_messages` + `test_runs`
   - Parse trace into `WeakStep` list: find steps with `exit_code != 0`, errors, retries
   - Call `RootCauseClassifier.classify(weak_steps, trace) → list[RootCause]`
   - Call `ImprovementSuggester.suggest(root_causes) → list[Improvement]`
   - Persist `PerformanceReport` to Postgres `perf_reports` table
   - Run async: emit Celery task `analyze_performance` → never blocks goal completion
3. Implement `RootCauseClassifier.classify(weak_steps, trace) → list[RootCause]`:
   - Rule-based first pass: map error patterns to categories (O(1))
   - LLM second pass for ambiguous cases: structured output with confidence scores
   - Return top 3 root causes by confidence

#### Days 99–100: Integration + minimum-data guard
1. Wire `PerfAnalyzer` into `EventLoop._handle_goal_complete()`:
   - If `goal.outcome != SUCCESS`: `analyze_performance.apply_async(goal_id, queue="low")`
   - If `goal.outcome == SUCCESS` and random sample (10%): also run analysis for baseline
2. Implement minimum-data guard:
   ```python
   def can_suggest_improvements(skill_name: str) -> bool:
       """Only suggest improvements when we have enough data."""
       count = eval_store.count(skill_name, since=30_days_ago)
       return count >= 5   # minimum 5 completed goals before suggesting
   ```
3. Expose `GET /perf/reports?goal_id=&since=&outcome=` endpoint
4. Write unit tests: failed coding task produces report attributing failure to correct `WeakStep`; report queryable by `goal_id` within 30s; guard returns `False` for < 5 records

### Week 21 — Skill optimizer
> Days 101–105. Automatically improve skill prompts from successful executions using DSPy.

#### Days 101–102: DSPy integration + TraceFilter
1. Install and configure DSPy:
   ```python
   import dspy
   class ModelRouterLM(dspy.LM):
       def __call__(self, prompt, **kwargs):
           return asyncio.run(model_router.route(TaskType.REASONING).generate(prompt))
   dspy.configure(lm=ModelRouterLM())
   ```
2. Implement `TraceFilter.select_demonstrations(skill_name, n=10) → list[Demonstration]`:
   - Query `eval_records` for `skill_name` where `score >= 0.8` (top quartile)
   - Sort by `score DESC, created_at DESC`
   - Convert to DSPy `Example` objects: `{inputs: ..., outputs: ...}`
   - Return top `n` examples as few-shot demonstrations
3. Define `SkillSignature` for DSPy from `SkillSpec`:
   ```python
   def skill_to_dspy_signature(spec: SkillSpec) -> type:
       """Dynamically generate DSPy Signature from SkillSpec YAML."""
       fields = {}
       for name, schema in spec.inputs.items():
           fields[name] = dspy.InputField(desc=schema.get("description", name))
       for name, schema in spec.outputs.items():
           fields[name] = dspy.OutputField(desc=schema.get("description", name))
       return type(f"{spec.name}Signature", (dspy.Signature,), fields)
   ```

#### Days 103–104: SkillOptimizer + ABRouter
1. Implement `SkillOptimizer.optimize(skill_name, version) → OptimizedSkill`:
   - Get skill spec and demonstrations
   - Build DSPy program from skill spec
   - Optimize using BootstrapFewShot
   - Extract new prompt from optimized program
   - Create new skill version
2. Implement `ABRouter`:
   - Store A/B assignment in Redis: `ab:{skill_name}:{session_id}` → `"A"` or `"B"` (TTL 24h)
   - `route(skill_name, session_id) → str`: deterministic 50/50 based on `hash(session_id) % 2`
   - Patch `SkillInvoker.execute()`: check `ABRouter.route()` → use current or candidate version
   - Log every invocation: `{skill_name, version_used, session_id, score}` for comparison
3. Implement `PromotionJob.run(skill_name) → PromotionDecision`:
   - Collect scores from A/B window (24h)
   - Compare means: promote if candidate > baseline, else rollback
   - Requires minimum 10 scores per version

#### Day 105: Optimization scheduler + eval set creation
1. Wire `SkillOptimizer` into nightly Celery Beat job: `optimize_skills.apply_async(queue="low")`
2. Implement `EvalSetBuilder.build(skill_name, n=50) → None`:
   - Pull top-50 successful traces from `eval_records`
   - Write to `config/eval_sets/{skill_name}_eval.jsonl`
   - Each line: `{"inputs": {...}, "expected_outputs": {...}}`
3. Write integration tests: `optimize()` produces new skill version with measurable score improvement on held-out set; `PromotionJob` rolls back degraded version within 24h; A/B test is transparent to callers

### Week 22 — Tool generator
> Days 106–110. Detect missing capabilities and generate new tools at runtime.

#### Days 106–107: GapDetector
1. Define `ToolGap` dataclass
2. Implement `GapDetector.scan(perf_reports: list[PerformanceReport]) → list[ToolGap]`:
   - Filter reports where `root_cause.category == MISSING_TOOL`
   - Extract `Improvement` objects where `action == "create_tool"`
   - Cluster similar improvements using embedding cosine similarity (Qdrant nearest-neighbor)
   - Cluster centroid becomes `ToolGap.description`
   - Return gaps with `frequency >= 3` (configurable: `MIN_GAP_FREQUENCY`)
3. Schedule `GapDetector.scan()` as daily Celery task: `detect_gaps.apply_async(queue="low")`
4. Store detected gaps in Postgres `tool_gaps` table
5. Write tests: 5 reports all mentioning "PDF parsing" cluster into one gap with frequency=5

#### Days 108–109: ToolGenerator + ToolTester
1. Implement `ToolGenerator.generate(gap: ToolGap) → GeneratedTool`:
   - Generate implementation via LLM with prompt template
   - Write to generated tools directory
   - Validate basic syntax with `python -m py_compile`
2. Implement `ToolTester.test(generated_tool: GeneratedTool, gap: ToolGap) → TestResult`:
   - Auto-generate test cases from `gap.example_inputs` and `gap.example_outputs`
   - Write tests to sandbox: `tools/generated/tests/test_{tool_name}.py`
   - Run via `TestRunnerTool.run()`
   - Return structured `TestResult`
3. Write tests: gap clustering produces correct groups; generated tool follows `Tool ABC` interface; tool with failing tests stays in draft status

#### Day 110: ToolValidator + auto-registration
1. Implement `ToolValidator.validate(generated_tool: GeneratedTool) → ValidationReport`:
   - Check class extends Tool ABC
   - Check required methods exist
   - Check input_schema is valid JSON Schema
   - Check required_scope references valid scope names
   - Run harm_classifier on the tool's execute() body
2. Auto-registration pipeline:
   ```
   ToolGap detected (frequency >= 3)
         ↓
   HarmClassifier.check(gap.description) — score >= 8 → REJECT
         ↓
   ToolGenerator.generate(gap) → GeneratedTool (status: "draft")
         ↓
   ToolTester.test() — any failure → status: "test_failed" (stop)
         ↓
   ToolValidator.validate() — any error → status: "invalid" (stop)
         ↓
   HarmClassifier.check(generated_code) — score >= 6 → status: "blocked" (stop)
         ↓
   ToolRegistry.register(tool) → status: "active"
         ↓
   GitTool.commit("feat: Auto-generate {tool_name} tool") → auditable history
   ```
3. Expose `GET /tools/generated` endpoint: list all generated tools with status + gap_id
4. Write integration test: detected gap triggers generation → validation → registration end-to-end

### Week 23 — Knowledge updater
> Days 111–115. Nightly batch consolidation of all learnings into durable long-term memory.

#### Days 111–112: FactExtractor + triple extraction
1. Define `Fact` dataclass
2. Implement `FactExtractor.extract(text: str, source_type: str, source_id: str, session_id: str) → list[Fact]`:
   - Use LLM prompt to extract factual knowledge triples
   - Return JSON array of triples converted to Fact objects
3. Fact extraction prompt: extract factual knowledge triples from text with subject, predicate, object, types, and confidence

#### Days 113–114: BeliefReviser + KnowledgeUpdater batch job
1. Implement `BeliefReviser.check(new_fact: Fact, session_id: str) → BeliefRevisionResult`:
   - Search knowledge graph for existing facts with same subject + predicate
   - If none: accept
   - If same object: update confidence (weighted average)
   - If different object: contradiction detected
2. Implement `KnowledgeUpdater.run_batch(date: date) → KnowledgeUpdate`:
   - Load all execution traces from the past 24h
   - Extract facts from each trace and output
   - Belief revision for each fact
   - Accept: create entities and relation, store in vector memory
   - Update confidence: update relation confidence
   - Conflict: store both facts with provenance for human review
   - Return KnowledgeUpdate with counts

#### Day 115: Schedule nightly batch + conflict review endpoint
1. Add Celery Beat schedule:
   ```python
   app.conf.beat_schedule = {
       "nightly-knowledge-update": {
           "task": "improvement.knowledge_updater.run_batch",
           "schedule": crontab(hour=2, minute=0),  # 2:00 AM daily
           "options": {"queue": "low"}
       }
   }
   ```
2. Expose endpoints:
   - `GET /knowledge/updates?since=` — list `KnowledgeUpdate` batch results
   - `GET /knowledge/conflicts` — list unresolved `FactConflict` objects
   - `POST /knowledge/conflicts/{id}/resolve` — human resolves a conflict
3. Write tests: nightly batch processes 50 traces; contradictory fact triggers `FactConflict` not silent overwrite; knowledge queryable via semantic search within 5 min of batch completion

### Week 24 — Self-reflection + meta-learning loop + final integration
> Days 116–120. The outermost improvement loop: weekly systemic analysis, proposal queue, and full system integration.

#### Days 116–117: WeeklySummarizer + SelfReflection
1. Implement `WeeklySummarizer.summarize(since: date) → WeeklyPerformanceSummary`:
   - Goals submitted, completed, failed, partial
   - Success rate, average/total cost
   - Top failure modes, worst/best skills
   - Most common tool gaps
   - Cost trend, knowledge growth
2. Implement `SelfReflection.reflect(summary: WeeklyPerformanceSummary) → MetaReflectionReport`:
   - Systemic issues, proposed new skills, principle updates, new tools
   - Overall assessment, flag for human review, confidence
3. Use `ToT` reasoning strategy for meta-reflection (explores multiple systemic hypotheses)

#### Days 118–119: ProposalQueue + notification system
1. Implement `ProposalQueue`:
   - Status: DRAFT, PENDING, APPROVED, REJECTED
   - Types: NEW_SKILL, PRINCIPLE_UPDATE, NEW_TOOL, SYSTEM_CONFIG
   - Key invariants:
     - Principle updates: always PENDING → never take effect without human APPROVED
     - New skills: DRAFT → activate as draft skill (no A/B test until approved)
     - New tools: handed to ToolGenerator pipeline (still goes through validation + harm check)
     - System config: stored as PENDING; human applies manually
2. Implement `HumanReviewNotifier.notify(report: MetaReflectionReport) → None`:
   - Notify via Slack, email, or webhook based on configuration
   - Always store report in Postgres `meta_reflections` table
   - Always expose via `GET /reflection/latest` endpoint
3. Expose endpoints:
   - `GET /proposals?status=&type=` — list proposals
   - `POST /proposals/{id}/approve` — approve a proposal
   - `POST /proposals/{id}/reject` — reject with reason
   - `GET /reflection/latest` — most recent `MetaReflectionReport`
   - `GET /reflection/history` — all weekly reports

#### Day 120: Full system integration + acceptance tests
1. Integration test — full self-improvement loop:
   - Seed 10 intentionally poor skill executions (score < 0.4)
   - PerfAnalyzer: produces PerformanceReports with SKILL_QUALITY root cause
   - SkillOptimizer: detects 10 low-score records → runs DSPy optimization
   - ABRouter: routes 50% of calls to new version for 24h
   - PromotionJob: new version scores higher → promotes
   - EvalStore: records improvement delta
2. Integration test — tool generation:
   - Seed 3 PerformanceReports with MISSING_TOOL root cause ("PDF parser")
   - GapDetector: clusters into ToolGap(description="PDF parsing", frequency=3)
   - ToolGenerator: generates pdf_parser_tool.py
   - ToolTester: all tests pass
   - ToolValidator: valid ABC implementation
   - HarmClassifier: safe (score=2)
   - ToolRegistry: registers "pdf_parser_tool" → available to agents
3. Run all 16 acceptance tests: `pytest -m acceptance -k phase6`
4. Run full system acceptance: submit complex goal that requires self-improvement to complete efficiently

## Definition of Done
All Phase 6 acceptance tests pass, including:
- Performance analyzer correctly attributes failures to root causes
- Skill optimizer improves skill prompts via DSPy with A/B testing and automatic promotion/rollback
- Tool generator detects missing tools, generates, tests, validates, and registers them
- Knowledge updater consolidates learnings nightly and handles belief revisions
- Self-reflection produces weekly meta-reflection reports with systemic analysis
- Full self-improvement loop closes: execute → measure → improve → execute