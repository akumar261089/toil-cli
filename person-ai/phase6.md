# Phase 6: Self-Improvement — Detailed Implementation Plan

> **Cognitive AI OS** · Weeks 20–24 · 5 Features · 30 Tasks · 16 Acceptance Tests

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Phase 5 Must Have Delivered](#2-what-phase-5-must-have-delivered)
3. [Build Order](#3-build-order)
4. [Repository Changes](#4-repository-changes)
5. [Week-by-Week Plan](#5-week-by-week-plan)
   - [Week 20 — Performance analyzer](#week-20--performance-analyzer)
   - [Week 21 — Skill optimizer](#week-21--skill-optimizer)
   - [Week 22 — Tool generator](#week-22--tool-generator)
   - [Week 23 — Knowledge updater](#week-23--knowledge-updater)
   - [Week 24 — Self-reflection + meta-learning loop + final integration](#week-24--self-reflection--meta-learning-loop--final-integration)
6. [Feature Specifications](#6-feature-specifications)
   - [F6.1 Performance analyzer — failure attribution](#f61-performance-analyzer--failure-attribution)
   - [F6.2 Skill optimizer — few-shot distillation with DSPy](#f62-skill-optimizer--few-shot-distillation-with-dspy)
   - [F6.3 Tool generator — runtime tool creation](#f63-tool-generator--runtime-tool-creation)
   - [F6.4 Knowledge updater — learning consolidation](#f64-knowledge-updater--learning-consolidation)
   - [F6.5 Self-reflection module + meta-learning loop](#f65-self-reflection-module--meta-learning-loop)
7. [Self-Improvement Loop Architecture](#7-self-improvement-loop-architecture)
8. [Evaluation Framework](#8-evaluation-framework)
9. [DSPy Optimization Pipeline](#9-dspy-optimization-pipeline)
10. [Data Models & Schemas](#10-data-models--schemas)
11. [Technology Stack Additions](#11-technology-stack-additions)
12. [Self-Improvement Demo](#12-self-improvement-demo)
13. [Risk Register](#13-risk-register)
14. [Definition of Done](#14-definition-of-done)

---

## 1. Executive Summary

Phase 6 closes the **outermost loop**. Where Phases 1–5 built a capable, persistent, observable system, Phase 6 makes it compound — it learns from every execution, improves its own skills, generates tools it's missing, and surfaces systemic weaknesses for human review.

At the end of Week 24, the system can:

- Analyze every completed goal execution and attribute failures to root causes
- Automatically distill high-performing reasoning traces into improved skill prompts via DSPy
- Detect recurring tool gaps and generate, test, and register new tools at runtime
- Consolidate learnings into long-term memory and the knowledge graph nightly
- Produce weekly meta-reflection reports identifying systemic issues and proposing fixes

**The system becomes adaptive — it gets measurably better at its own tasks over time.**

```
Phases 1–5 were:  build capability → observe → repeat (human-driven improvement)
Phase 6 is:       execute → measure → improve → execute (machine-driven improvement)
```

### What changes from Phase 5

| Dimension     | Phase 5                                | Phase 6                                                   |
| ------------- | -------------------------------------- | --------------------------------------------------------- |
| Skill quality | Fixed at authoring time                | Continuously optimized from execution data                |
| Tool set      | Fixed 4 built-in tools + Phase 4 tools | Dynamically extended at runtime                           |
| Learning      | Knowledge graph updated from outputs   | Full belief revision + fact consolidation nightly         |
| Improvement   | Human-driven (edit YAML, redeploy)     | Machine-driven (DSPy optimization, auto-registration)     |
| Reflection    | None                                   | Weekly meta-report with systemic analysis                 |
| Observability | Traces + metrics                       | + Eval scores + skill version history + improvement diffs |

---

## 2. What Phase 5 Must Have Delivered

Before starting Phase 6, verify all Phase 5 acceptance criteria pass:

| Module            | Required capability                                                 |
| ----------------- | ------------------------------------------------------------------- |
| `event_loop`      | Persists goals on restart; cron triggers; SIGTERM graceful shutdown |
| `celery_queue`    | 3 priority queues; retry with backoff; dead-letter to Postgres      |
| `vector_memory`   | Qdrant store + hybrid search; session isolation                     |
| `knowledge_graph` | Neo4j entity + relation; subgraph query                             |
| `opentelemetry`   | Root trace per goal; Prometheus metrics scraping                    |
| `debug_console`   | SSE log stream; secret redaction                                    |

> **Do not start Phase 6 if any Phase 5 acceptance test is failing.**

---

## 3. Build Order

```
1. EvalStore + EvalHarness          ← evaluation infrastructure used by all Phase 6 features
         ↓
2. PerfAnalyzer                     ← analyzes completed goals; produces PerformanceReports
         ↓
3. SkillOptimizer                   ← uses PerfAnalyzer output + EvalHarness; requires DSPy
         ↓
4. GapDetector + ToolGenerator      ← uses PerfAnalyzer output; generates + registers tools
         ↓
5. KnowledgeUpdater                 ← uses execution traces; updates VectorMemory + KG
         ↓
6. SelfReflection + MetaLearningLoop ← last: weekly review of all above; closes outer loop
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

---

## 5. Week-by-Week Plan

### Week 20 — Performance analyzer

> Days 96–100. Build the observation foundation: measure what happened, attribute why it went wrong.

#### Day 96: EvalStore + evaluation infrastructure

1. Define `EvalRecord` dataclass:
   ```python
   EvalRecord {
       id: UUID
       skill_name: str
       skill_version: str
       input_hash: str
       inputs: dict
       expected_outputs: dict
       actual_outputs: dict
       score: float            # 0.0–1.0
       scorer: str             # "exact_match" | "llm_judge" | "schema_match"
       latency_ms: int
       cost_usd: float
       agent_type: str | None
       session_id: str | None
       goal_id: UUID | None
       created_at: datetime
   }
   ```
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

```python
class Scorer:
    @staticmethod
    def exact_match(actual: dict, expected: dict, field: str) -> float:
        """1.0 if values match exactly, 0.0 otherwise."""
        return 1.0 if actual.get(field) == expected.get(field) else 0.0

    @staticmethod
    def schema_match(actual: dict, expected_schema: dict) -> float:
        """1.0 if all required fields present and types correct, else fraction correct."""
        required = expected_schema.get("required", list(expected_schema.keys()))
        correct = sum(1 for k in required if k in actual and type(actual[k]) == type(expected_schema.get(k)))
        return correct / max(len(required), 1)

    @staticmethod
    async def llm_judge(actual: dict, expected: dict, criteria: str) -> float:
        """Use FAST model to score quality 0.0-1.0 based on criteria."""
        prompt = f"""
        Score this output 0.0-1.0 based on the criteria: {criteria}

        Expected behavior: {json.dumps(expected)}
        Actual output: {json.dumps(actual)}

        Return ONLY a float between 0.0 and 1.0. Nothing else.
        """
        response = await model_router.route(TaskType.FAST).generate(prompt)
        return max(0.0, min(1.0, float(response.text.strip())))
```

#### Days 97–98: PerfAnalyzer

1. Define `PerformanceReport` dataclass:

   ```python
   PerformanceReport {
       id: UUID
       goal_id: UUID
       session_id: str
       outcome: Outcome              # SUCCESS | FAILURE | PARTIAL
       weak_steps: list[WeakStep]
       root_causes: list[RootCause]
       suggested_improvements: list[Improvement]
       total_cost_usd: float
       wall_clock_seconds: float
       fix_iterations: int           # for CodingAgent: how many test-fix cycles
       created_at: datetime
   }

   WeakStep {
       step_name: str               # LangGraph node name
       agent_type: str
       failure_type: str            # "model_error" | "tool_error" | "timeout" | "wrong_output"
       duration_ms: int
       cost_usd: float
       error_message: str | None
   }

   RootCause {
       category: RootCauseCategory
       description: str
       confidence: float            # 0.0–1.0
       affected_steps: list[str]
   }

   Improvement {
       target: str                  # "skill:{name}" | "tool:{name}" | "agent:{type}" | "prompt:{id}"
       action: str                  # "optimize_prompt" | "create_tool" | "add_example" | "fix_bug"
       priority: int                # 1 (high) to 5 (low)
       rationale: str
   }

   class RootCauseCategory(str, Enum):
       MODEL_SELECTION  = "model_selection"    # wrong model for task type
       SKILL_QUALITY    = "skill_quality"      # skill prompt produced wrong output
       TOOL_FAILURE     = "tool_failure"       # tool execution error
       CONTEXT_LOSS     = "context_loss"       # agent lost context mid-workflow
       PLANNING_ERROR   = "planning_error"     # decomposition produced bad task graph
       MISSING_TOOL     = "missing_tool"       # no tool available for required operation
       BUDGET_EXCEEDED  = "budget_exceeded"    # session cost limit hit
       TIMEOUT          = "timeout"            # operation exceeded time limit
   ```

2. Implement `PerfAnalyzer.analyze(completed_goal: CompletedGoal) → PerformanceReport`:
   - Load full execution trace from `reasoning_traces` + `agent_messages` + `test_runs`
   - Parse trace into `WeakStep` list: find steps with `exit_code != 0`, errors, retries
   - Call `RootCauseClassifier.classify(weak_steps, trace) → list[RootCause]`
   - Call `ImprovementSuggester.suggest(root_causes) → list[Improvement]`
   - Persist `PerformanceReport` to Postgres `perf_reports` table
   - **Run async**: emit Celery task `analyze_performance` → never blocks goal completion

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

---

### Week 21 — Skill optimizer

> Days 101–105. Automatically improve skill prompts from successful executions using DSPy.

#### Days 101–102: DSPy integration + TraceFilter

1. Install and configure DSPy:

   ```python
   import dspy

   # Configure DSPy to use our model router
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

   ```python
   async def optimize(self, skill_name: str, version: str) -> OptimizedSkill:
       spec = skill_registry.get(skill_name, version)
       demonstrations = trace_filter.select_demonstrations(skill_name, n=10)

       if len(demonstrations) < 10:
           raise InsufficientDataError(f"Need 10 demos, have {len(demonstrations)}")

       # Build DSPy program from skill spec
       signature = skill_to_dspy_signature(spec)
       program = dspy.ChainOfThought(signature)

       # Optimize using BootstrapFewShot
       optimizer = dspy.BootstrapFewShot(
           metric=self._eval_metric(skill_name),
           max_bootstrapped_demos=4,
           max_labeled_demos=len(demonstrations)
       )

       optimized_program = optimizer.compile(
           program,
           trainset=demonstrations
       )

       # Extract new prompt from optimized program
       new_prompt = optimized_program.predict.signature.__doc__

       # Create new skill version
       new_version = bump_version(version)
       new_spec = spec.model_copy(update={
           "version": new_version,
           "steps": update_prompt_in_steps(spec.steps, new_prompt)
       })

       return OptimizedSkill(
           skill_name=skill_name,
           version_old=version,
           version_new=new_version,
           prompt_diff=unified_diff(old_prompt, new_prompt),
           spec=new_spec
       )
   ```

2. Implement `ABRouter`:
   - Store A/B assignment in Redis: `ab:{skill_name}:{session_id}` → `"A"` or `"B"` (TTL 24h)
   - `route(skill_name, session_id) → str`: deterministic 50/50 based on `hash(session_id) % 2`
   - Patch `SkillInvoker.execute()`: check `ABRouter.route()` → use current or candidate version
   - Log every invocation: `{skill_name, version_used, session_id, score}` for comparison

3. Implement `PromotionJob.run(skill_name) → PromotionDecision`:

   ```python
   async def run(self, skill_name: str) -> PromotionDecision:
       candidate = ab_store.get_candidate(skill_name)
       if not candidate:
           return PromotionDecision(action="no_candidate")

       # Collect scores from A/B window (24h)
       baseline_scores = eval_store.query(skill_name, candidate.version_old, since=24h)
       candidate_scores = eval_store.query(skill_name, candidate.version_new, since=24h)

       if len(baseline_scores) < 10 or len(candidate_scores) < 10:
           return PromotionDecision(action="insufficient_data")

       baseline_mean = statistics.mean(r.score for r in baseline_scores)
       candidate_mean = statistics.mean(r.score for r in candidate_scores)

       if candidate_mean > baseline_mean:
           await skill_registry.promote(skill_name, candidate.version_new)
           return PromotionDecision(action="promoted", score_improvement=candidate_mean - baseline_mean)
       else:
           await skill_registry.rollback(skill_name, candidate.version_old)
           return PromotionDecision(action="rolled_back", score_delta=candidate_mean - baseline_mean)
   ```

#### Day 105: Optimization scheduler + eval set creation

1. Wire `SkillOptimizer` into nightly Celery Beat job: `optimize_skills.apply_async(queue="low")`
2. Implement `EvalSetBuilder.build(skill_name, n=50) → None`:
   - Pull top-50 successful traces from `eval_records`
   - Write to `config/eval_sets/{skill_name}_eval.jsonl`
   - Each line: `{"inputs": {...}, "expected_outputs": {...}}`
3. Write integration tests: `optimize()` produces new skill version with measurable score improvement on held-out set; `PromotionJob` rolls back degraded version within 24h; A/B test is transparent to callers

---

### Week 22 — Tool generator

> Days 106–110. Detect missing capabilities and generate new tools at runtime.

#### Days 106–107: GapDetector

1. Define `ToolGap` dataclass:
   ```python
   ToolGap {
       id: UUID
       description: str              # natural language description of missing capability
       example_inputs: list[dict]
       example_outputs: list[dict]
       frequency: int                # how many PerformanceReports mention this gap
       first_detected: datetime
       last_detected: datetime
       sessions_affected: list[str]
       root_cause_ids: list[UUID]
   }
   ```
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

   ```python
   async def generate(self, gap: ToolGap) -> GeneratedTool:
       # Step 1: Generate implementation
       prompt = load_prompt("improvement/tool_generate.yaml").render(
           gap_description=gap.description,
           example_inputs=gap.example_inputs,
           example_outputs=gap.example_outputs,
           tool_abc_interface=TOOL_ABC_INTERFACE_DOCSTRING,
           existing_tools=[t.name for t in tool_registry.list()]
       )
       response = await model_router.route(TaskType.CODING).generate(prompt)
       code = extract_python_code_block(response.text)

       # Step 2: Write to generated tools directory
       tool_name = extract_class_name(code).lower() + "_tool"
       file_path = f"tools/generated/{tool_name}.py"
       await file_tool.write(file_path, code)

       # Step 3: Validate basic syntax
       syntax_result = await bash_tool.execute(f"python -m py_compile {file_path}")
       if syntax_result.exit_code != 0:
           raise ToolGenerationError(f"Syntax error: {syntax_result.stderr}")

       return GeneratedTool(
           name=tool_name,
           file_path=file_path,
           code=code,
           gap_id=gap.id,
           status="draft"
       )
   ```

2. Implement `ToolTester.test(generated_tool: GeneratedTool, gap: ToolGap) → TestResult`:
   - Auto-generate test cases from `gap.example_inputs` and `gap.example_outputs`:

     ```python
     async def generate_tests(gap: ToolGap, tool_name: str) -> str:
         prompt = f"""
         Write pytest tests for the tool '{tool_name}'.
         The tool should handle these example inputs and produce these outputs:
         Examples: {json.dumps(list(zip(gap.example_inputs, gap.example_outputs)), indent=2)}

         Write at minimum:
         - One test per example input/output pair
         - One test for missing required inputs (should raise ValueError)
         - One test for invalid input types (should raise TypeError)

         Output ONLY the Python test code. No explanation.
         """
         response = await model_router.route(TaskType.CODING).generate(prompt)
         return extract_python_code_block(response.text)
     ```

   - Write tests to sandbox: `tools/generated/tests/test_{tool_name}.py`
   - Run via `TestRunnerTool.run()`
   - Return structured `TestResult`

3. Write tests: gap clustering produces correct groups; generated tool follows `Tool ABC` interface; tool with failing tests stays in draft status

#### Day 110: ToolValidator + auto-registration

1. Implement `ToolValidator.validate(generated_tool: GeneratedTool) → ValidationReport`:

   ```python
   ValidationReport {
       valid: bool
       errors: list[ValidationError]
       warnings: list[str]
   }

   def validate(self, tool: GeneratedTool) -> ValidationReport:
       errors = []

       # 1. Check class extends Tool ABC
       tree = ast.parse(tool.code)
       classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
       if not any("Tool" in [b.id for b in c.bases if isinstance(b, ast.Name)] for c in classes):
           errors.append(ValidationError("Class must extend Tool ABC"))

       # 2. Check required methods exist
       for method in ["execute", "name", "description", "input_schema", "required_scope"]:
           if not any(isinstance(n, ast.FunctionDef) and n.name == method
                     for n in ast.walk(tree)):
               errors.append(ValidationError(f"Missing required method/property: {method}"))

       # 3. Check input_schema is valid JSON Schema
       # 4. Check required_scope references valid scope names
       # 5. Run harm_classifier on the tool's execute() body

       return ValidationReport(valid=len(errors) == 0, errors=errors)
   ```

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

---

### Week 23 — Knowledge updater

> Days 111–115. Nightly batch consolidation of all learnings into durable long-term memory.

#### Days 111–112: FactExtractor + triple extraction

1. Define `Fact` dataclass:
   ```python
   Fact {
       id: UUID
       subject: str              # entity name
       subject_type: str
       predicate: str            # relation type
       object: str               # entity name or literal value
       object_type: str
       confidence: float         # 0.0–1.0
       source_type: str          # "agent_output" | "reasoning_trace" | "tool_result"
       source_id: str            # goal_id, task_id, etc.
       session_id: str
       extracted_at: datetime
   }
   ```
2. Implement `FactExtractor.extract(text: str, source_type: str, source_id: str, session_id: str) → list[Fact]`:

   ```python
   async def extract(self, text: str, ...) -> list[Fact]:
       prompt = load_prompt("improvement/fact_extract.yaml").render(text=text)
       response = await model_router.route(TaskType.FAST).generate(prompt)

       # LLM returns JSON array of triples
       raw_triples = json.loads(response.text)
       facts = []
       for triple in raw_triples:
           facts.append(Fact(
               subject=triple["subject"],
               subject_type=triple["subject_type"],
               predicate=triple["predicate"],
               object=triple["object"],
               object_type=triple["object_type"],
               confidence=triple.get("confidence", 0.7),
               source_type=source_type,
               source_id=source_id,
               session_id=session_id
           ))
       return facts
   ```

3. Fact extraction prompt (`prompts/improvement/fact_extract.yaml`):
   ```yaml
   system: |
     Extract factual knowledge triples from text.
     Return ONLY a JSON array. No preamble. No explanation.
     Each triple: {"subject": str, "subject_type": str, "predicate": str,
                   "object": str, "object_type": str, "confidence": float}
     subject_type/object_type: "Person"|"Library"|"API"|"Concept"|"Error"|"Project"|"Tool"
     predicate: "USES"|"CAUSES"|"FIXES"|"DEPENDS_ON"|"IS_A"|"HAS_PROPERTY"|"AUTHORED_BY"
     confidence: 0.0-1.0 (how certain you are this is a fact, not an opinion)
   user: |
     Text: {text}
   ```

#### Days 113–114: BeliefReviser + KnowledgeUpdater batch job

1. Implement `BeliefReviser.check(new_fact: Fact, session_id: str) → BeliefRevisionResult`:

   ```python
   BeliefRevisionResult {
       action: str         # "accept" | "conflict" | "update_confidence" | "reject"
       conflicting_fact: Fact | None
       explanation: str
   }

   async def check(self, new_fact: Fact, session_id: str) -> BeliefRevisionResult:
       # Search knowledge graph for existing facts with same subject + predicate
       existing = await kg.query(
           "MATCH (s:Entity {name: $subject, session_id: $session_id})"
           "-[r:{predicate}]->(o:Entity) RETURN o.name, r.confidence",
           subject=new_fact.subject, predicate=new_fact.predicate,
           session_id=session_id
       )

       if not existing:
           return BeliefRevisionResult(action="accept")

       existing_object = existing[0]["o.name"]
       if existing_object == new_fact.object:
           # Same fact — update confidence (weighted average)
           new_conf = (existing[0]["r.confidence"] + new_fact.confidence) / 2
           return BeliefRevisionResult(action="update_confidence", explanation=f"Confidence updated to {new_conf:.2f}")
       else:
           # Contradiction detected
           return BeliefRevisionResult(
               action="conflict",
               conflicting_fact=Fact(subject=new_fact.subject, predicate=new_fact.predicate,
                                     object=existing_object, ...),
               explanation=f"Contradicts existing: {new_fact.subject} {new_fact.predicate} {existing_object}"
           )
   ```

2. Implement `KnowledgeUpdater.run_batch(date: date) → KnowledgeUpdate`:

   ```python
   async def run_batch(self, date: date) -> KnowledgeUpdate:
       log.info("knowledge_updater.batch.started", date=str(date))
       new_facts = 0
       updated_relations = 0
       conflicts = 0

       # 1. Load all execution traces from the past 24h
       traces = await reasoning_trace_store.query(since=date - timedelta(days=1))
       agent_outputs = await session_memory.query_by_date(date)

       # 2. Extract facts from each trace and output
       all_facts = []
       for trace in traces:
           for step in trace.steps:
               facts = await fact_extractor.extract(
                   step.observation or step.thought,
                   source_type="reasoning_trace",
                   source_id=str(trace.task_id),
                   session_id=trace.session_id
               )
               all_facts.extend(facts)

       # 3. Belief revision for each fact
       for fact in all_facts:
           result = await belief_reviser.check(fact, fact.session_id)
           if result.action == "accept":
               await kg.create_entity(fact.subject, fact.subject_type, {}, fact.session_id)
               await kg.create_entity(fact.object, fact.object_type, {}, fact.session_id)
               await kg.add_relation(fact.subject, fact.predicate, fact.object, fact.confidence)
               await vector_memory.store(
                   content=f"{fact.subject} {fact.predicate} {fact.object}",
                   type="fact",
                   metadata={"confidence": fact.confidence, "source_id": fact.source_id},
                   session_id=fact.session_id
               )
               new_facts += 1
           elif result.action == "update_confidence":
               await kg.update_relation_confidence(...)
               updated_relations += 1
           elif result.action == "conflict":
               # Store both facts with provenance; flag for human review
               await conflict_store.save(FactConflict(
                   fact_a=result.conflicting_fact,
                   fact_b=fact,
                   detected_at=datetime.utcnow()
               ))
               conflicts += 1

       log.info("knowledge_updater.batch.completed",
                new_facts=new_facts, updated_relations=updated_relations, conflicts=conflicts)

       return KnowledgeUpdate(new_facts=new_facts,
                             updated_relations=updated_relations,
                             deprecated_beliefs=0,
                             conflicts=conflicts)
   ```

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

---

### Week 24 — Self-reflection + meta-learning loop + final integration

> Days 116–120. The outermost improvement loop: weekly systemic analysis, proposal queue, and full system integration.

#### Days 116–117: WeeklySummarizer + SelfReflection

1. Implement `WeeklySummarizer.summarize(since: date) → WeeklyPerformanceSummary`:

   ```python
   WeeklyPerformanceSummary {
       week_start: date
       goals_submitted: int
       goals_completed: int
       goals_failed: int
       goals_partial: int
       success_rate: float
       average_cost_usd: float
       total_cost_usd: float
       top_failure_modes: list[tuple[RootCauseCategory, int]]   # (category, count)
       worst_skills: list[tuple[str, float]]   # (skill_name, avg_score)
       best_skills: list[tuple[str, float]]
       most_common_tool_gaps: list[str]
       cost_trend: str   # "increasing" | "stable" | "decreasing"
       knowledge_growth: KnowledgeUpdate   # from nightly batches this week
   }
   ```

2. Implement `SelfReflection.reflect(summary: WeeklyPerformanceSummary) → MetaReflectionReport`:

   ```python
   MetaReflectionReport {
       week_start: date
       systemic_issues: list[SystemicIssue]
       proposed_new_skills: list[SkillProposal]
       proposed_principle_updates: list[PrincipleProposal]
       proposed_new_tools: list[ToolProposal]
       overall_assessment: str      # "improving" | "stable" | "degrading"
       flag_for_human_review: bool  # True if any blocking proposals
       confidence: float
   }

   SystemicIssue {
       category: str
       description: str
       evidence: list[str]          # references to PerformanceReports
       severity: str                # "low" | "medium" | "high"
       recommended_action: str
   }

   SkillProposal { name, description, rationale, estimated_impact }
   PrincipleProposal { principle_id, proposed_change, rationale, requires_human: True }
   ToolProposal { name, description, rationale, gap_id }
   ```

3. Use `ToT` reasoning strategy for meta-reflection (explores multiple systemic hypotheses):
   ```python
   trace = await reasoning_engine.reason(ReasoningRequest(
       question=f"Analyze this week's system performance. What are the systemic issues?",
       strategy=Strategy.TOT,
       context={
           "summary": summary.model_dump(),
           "perf_reports": recent_perf_reports,
           "skill_eval_trends": skill_trends,
           "tool_gap_history": gap_history
       },
       max_steps=3  # 3 branches in ToT
   ))
   ```

#### Days 118–119: ProposalQueue + notification system

1. Implement `ProposalQueue`:

   ```python
   class ProposalStatus(str, Enum):
       DRAFT    = "draft"      # newly created by SelfReflection
       PENDING  = "pending"    # awaiting human review
       APPROVED = "approved"   # human approved → take effect
       REJECTED = "rejected"   # human rejected → discard

   class ProposalType(str, Enum):
       NEW_SKILL       = "new_skill"
       PRINCIPLE_UPDATE = "principle_update"
       NEW_TOOL        = "new_tool"
       SYSTEM_CONFIG   = "system_config"
   ```

2. Key invariants for proposals:
   - **Principle updates**: always `PENDING` → never take effect without human `APPROVED`
   - **New skills**: `DRAFT` → activate as draft skill (no A/B test until approved)
   - **New tools**: handed to `ToolGenerator` pipeline (still goes through validation + harm check)
   - **System config**: stored as `PENDING`; human applies manually

3. Implement `HumanReviewNotifier.notify(report: MetaReflectionReport) → None`:
   - If `NOTIFICATION_CHANNEL == "slack"`: POST to Slack webhook via `HttpTool`
   - If `NOTIFICATION_CHANNEL == "email"`: SMTP send via Python `smtplib`
   - If `NOTIFICATION_CHANNEL == "webhook"`: POST to `REVIEW_WEBHOOK_URL`
   - Always: store report in Postgres `meta_reflections` table
   - Always: expose via `GET /reflection/latest` endpoint

4. Expose endpoints:
   - `GET /proposals?status=&type=` — list proposals
   - `POST /proposals/{id}/approve` — approve a proposal
   - `POST /proposals/{id}/reject` — reject with reason
   - `GET /reflection/latest` — most recent `MetaReflectionReport`
   - `GET /reflection/history` — all weekly reports

#### Day 120: Full system integration + acceptance tests

1. Integration test — full self-improvement loop:
   ```
   Seed 10 intentionally poor skill executions (score < 0.4)
         ↓
   PerfAnalyzer: produces PerformanceReports with SKILL_QUALITY root cause
         ↓
   SkillOptimizer: detects 10 low-score records → runs DSPy optimization
         ↓
   ABRouter: routes 50% of calls to new version for 24h
         ↓
   PromotionJob: new version scores higher → promotes
         ↓
   EvalStore: records improvement delta
   ```
2. Integration test — tool generation:
   ```
   Seed 3 PerformanceReports with MISSING_TOOL root cause ("PDF parser")
         ↓
   GapDetector: clusters into ToolGap(description="PDF parsing", frequency=3)
         ↓
   ToolGenerator: generates pdf_parser_tool.py
         ↓
   ToolTester: all tests pass
         ↓
   ToolValidator: valid ABC implementation
         ↓
   HarmClassifier: safe (score=2)
         ↓
   ToolRegistry: registers "pdf_parser_tool" → available to agents
   ```
3. Run all 16 acceptance tests: `pytest -m acceptance -k phase6`
4. Run full system acceptance: submit complex goal that requires self-improvement to complete efficiently

---

## 6. Feature Specifications

---

### F6.1 Performance analyzer — failure attribution

> **Tag:** Self-improvement · **Week:** 20, Days 97–100

#### Purpose

After every goal completion — success or failure — a structured analysis identifies **which steps underperformed**, **why they failed**, and **what should be improved**. This is the observation signal that feeds all other Phase 6 features. Without accurate failure attribution, improvement is guesswork.

#### Inputs

```python
CompletedGoal {
    goal_id: UUID
    session_id: str
    outcome: Outcome            # SUCCESS | FAILURE | PARTIAL
    execution_trace: list[TraceSpan]   # from OpenTelemetry
    reasoning_traces: list[ReasoningTrace]
    test_runs: list[TestResult] | None
    agent_handles: list[AgentHandle]
    total_cost_usd: float
    wall_clock_seconds: float
}
```

#### Outputs

```python
PerformanceReport {
    id: UUID
    goal_id: UUID
    outcome: Outcome
    weak_steps: list[WeakStep]
    root_causes: list[RootCause]
    suggested_improvements: list[Improvement]
    total_cost_usd: float
    wall_clock_seconds: float
    fix_iterations: int
    created_at: datetime
}
```

#### Root Cause Classifier — Rule Engine (first pass)

```python
RULES = [
    # Pattern → RootCauseCategory, confidence
    (re.compile(r"TimeoutError|timed.?out"), RootCauseCategory.TIMEOUT, 0.95),
    (re.compile(r"BudgetExceeded"), RootCauseCategory.BUDGET_EXCEEDED, 1.0),
    (re.compile(r"PathSecurityError|PermissionDenied"), RootCauseCategory.TOOL_FAILURE, 0.9),
    (re.compile(r"AssertionError|assert.*failed"), RootCauseCategory.SKILL_QUALITY, 0.75),
    (re.compile(r"no tool|tool not found|missing capability"), RootCauseCategory.MISSING_TOOL, 0.9),
    (re.compile(r"CyclicDependency|task graph"), RootCauseCategory.PLANNING_ERROR, 0.85),
    (re.compile(r"context.?window|token.?limit"), RootCauseCategory.CONTEXT_LOSS, 0.9),
]

def rule_classify(error_text: str) -> RootCause | None:
    for pattern, category, confidence in RULES:
        if pattern.search(error_text, re.IGNORECASE):
            return RootCause(category=category, confidence=confidence,
                            description=error_text[:200])
    return None
```

#### Contracts & Invariants

- Analysis runs **asynchronously** via Celery `low` queue — never blocks goal completion
- Analysis runs for both failures AND 10% of successes (baseline measurement)
- Minimum 5 completed goals before `Improvement` suggestions are generated (`can_suggest_improvements()`)
- Reports stored in Postgres `perf_reports` table, indexed by `goal_id` and `session_id`
- Rule engine classifies ≥ 80% of errors without LLM call; LLM used only for ambiguous cases

#### Implementation Steps

1. Define all dataclasses: `PerformanceReport`, `WeakStep`, `RootCause`, `Improvement`
2. Implement `PerfAnalyzer.analyze(completed_goal) → PerformanceReport`
3. Implement `RootCauseClassifier.classify(weak_steps, trace) → list[RootCause]`:
   - Rule engine first pass
   - LLM structured output for ambiguous cases
4. Implement `ImprovementSuggester.suggest(root_causes) → list[Improvement]`
5. Wire into `EventLoop._handle_goal_complete()` as async Celery task
6. Expose `GET /perf/reports` endpoint with filtering

#### Acceptance Criteria

- [ ] Failed coding task (test failure on iteration 3) produces report attributing failure to `SKILL_QUALITY`
- [ ] Report stored and retrievable by `goal_id` within 30s of goal completion
- [ ] `Improvement` suggestions only appear after ≥ 5 completed goals (guard test)
- [ ] Rule engine classifies error text without LLM in < 10ms (unit test with mock LLM)

---

### F6.2 Skill optimizer — few-shot distillation with DSPy

> **Tag:** Self-improvement · **Week:** 21, Days 101–105

#### Purpose

Takes high-performing execution traces as demonstrations and uses **DSPy BootstrapFewShot** to automatically rewrite skill prompts to be more effective. Improvements are A/B tested before promotion. Poor candidates roll back automatically. The system's skills get measurably better with every cycle — no manual prompt engineering required.

#### Inputs

```python
OptimizationRequest {
    skill_name: str
    current_version: str
    min_demonstrations: int = 10    # minimum successful traces required
    eval_set_path: str | None       # path to held-out JSONL eval set
    metric: str = "llm_judge"       # "exact_match" | "schema_match" | "llm_judge"
}
```

#### Outputs

```python
OptimizedSkill {
    skill_name: str
    version_old: str
    version_new: str
    prompt_diff: str                # unified diff of old vs new prompt
    eval_score_before: float
    eval_score_after: float
    score_improvement: float        # eval_score_after - eval_score_before
    demonstrations_used: int
    optimization_duration_ms: int
    status: str                     # "promoted" | "rolled_back" | "pending_ab_test"
}
```

#### DSPy Optimization Flow

```python
# 1. Select high-quality demonstrations (score >= 0.8)
trainset = [
    dspy.Example(inputs=r.inputs, outputs=r.actual_outputs).with_inputs(*r.inputs.keys())
    for r in eval_store.query(skill_name, min_score=0.8, limit=50)
    if r.score >= 0.8
][:10]  # top 10

# 2. Define program
class SkillProgram(dspy.Module):
    def __init__(self):
        self.predict = dspy.ChainOfThought(skill_signature)

    def forward(self, **inputs):
        return self.predict(**inputs)

program = SkillProgram()

# 3. Define metric
def eval_metric(example, prediction, trace=None):
    return asyncio.run(llm_judge(prediction, example.outputs))

# 4. Run BootstrapFewShot
optimizer = dspy.BootstrapFewShot(
    metric=eval_metric,
    max_bootstrapped_demos=4,
    max_labeled_demos=len(trainset)
)
optimized = optimizer.compile(program, trainset=trainset)

# 5. Extract optimized prompt + create new skill version
new_prompt = extract_prompt_from_program(optimized)
new_version = register_new_skill_version(skill_name, new_prompt)
```

#### A/B Test Protocol

```
Day 0:  SkillOptimizer produces candidate version N+1
        ABRouter stores: ab:{skill_name}:candidate = N+1

Day 0–1: ABRouter routes 50/50 traffic
          Version N  → EvalStore records with version=N
          Version N+1 → EvalStore records with version=N+1

Day 1:  PromotionJob runs:
          IF mean(N+1 scores) > mean(N scores): promote N+1
          ELSE: rollback to N, discard N+1

Promotion:  SkillRegistry.set_default(skill_name, N+1)
            ABRouter.clear_candidate(skill_name)
            Log: "skill.promoted", improvement=+0.08

Rollback:   SkillRegistry.set_default(skill_name, N)
            ABRouter.clear_candidate(skill_name)
            Log: "skill.rolled_back", delta=-0.03
```

#### Contracts & Invariants

- Optimization only runs when ≥ 10 high-quality demonstrations exist (score ≥ 0.8)
- New version is A/B tested for exactly 24h before promotion decision
- If candidate scores ≤ current version: automatic rollback, no human needed
- Optimization runs in `low` priority Celery queue — never interrupts production traffic
- All version history stored in `skill_versions` table — full audit trail of every change

#### Implementation Steps

1. Implement DSPy integration: `ModelRouterLM`, `skill_to_dspy_signature()`
2. Implement `TraceFilter.select_demonstrations()`
3. Implement `SkillOptimizer.optimize()` with full DSPy pipeline
4. Implement `ABRouter`: Redis-backed 50/50 routing + version logging
5. Implement `PromotionJob.run()`: score comparison + promote/rollback
6. Wire nightly optimization as Celery Beat job

#### Acceptance Criteria

- [ ] Optimizer produces new skill version with measurably higher score on held-out eval set
- [ ] Candidate version scoring lower than baseline triggers automatic rollback within 24h
- [ ] Optimization runs in `low` queue without affecting latency of production skill calls
- [ ] Full version history queryable: `GET /skills/{name}/versions` returns all versions + scores

---

### F6.3 Tool generator — runtime tool creation

> **Tag:** Self-improvement · **Week:** 22, Days 106–110

#### Purpose

When the system repeatedly encounters an operation it has no tool for, it **designs, implements, tests, validates, and registers a new tool** — extending its own capabilities without human intervention. New tools are committed to version control for full auditability.

#### Inputs

```python
ToolGap {
    id: UUID
    description: str
    example_inputs: list[dict]
    example_outputs: list[dict]
    frequency: int               # must be >= MIN_GAP_FREQUENCY (default 3)
    sessions_affected: list[str]
}
```

#### Outputs

```python
GeneratedTool {
    name: str
    file_path: str
    code: str
    gap_id: UUID
    test_file_path: str
    test_result: TestResult
    validation_report: ValidationReport
    harm_score: int              # from HarmClassifier (must be < 6 to register)
    status: ToolStatus           # draft | test_failed | invalid | blocked | active
    registered_at: datetime | None
    git_commit_sha: str | None
}
```

#### Tool ABC Interface (provided to LLM in generation prompt)

```python
TOOL_ABC_INTERFACE_DOCSTRING = '''
from abc import ABC, abstractmethod

class Tool(ABC):
    """Base class for all AI OS tools. ALL methods are required."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Snake_case tool name. Used for registry lookup and logging."""

    @property
    @abstractmethod
    def description(self) -> str:
        """One sentence describing what this tool does. Used by agents for tool selection."""

    @property
    @abstractmethod
    def input_schema(self) -> dict:
        """JSON Schema for validate inputs. Must include 'required' and 'properties'."""

    @property
    @abstractmethod
    def required_scope(self) -> list[str]:
        """Permission scopes required. Choose from: BASH_EXEC, FILESYSTEM_READ,
           FILESYSTEM_WRITE, WEB_SEARCH, HTTP_GET, HTTP_POST, PUSH_ALLOWED."""

    @abstractmethod
    async def execute(self, args: dict) -> ToolResult:
        """Execute the tool. Args are pre-validated against input_schema.
        Must return ToolResult {stdout, stderr, exit_code, duration_ms}."""
'''
```

#### Generation + Validation Pipeline

```
Gap detected (frequency >= 3)
      ↓
HarmClassifier.check(gap.description)
      ├── score >= 8: REJECT gap entirely (don't generate)
      └── score < 8: proceed
      ↓
ToolGenerator.generate(gap)
      ├── LLM generates Python code
      ├── Syntax check: python -m py_compile
      └── GeneratedTool(status="draft")
      ↓
ToolTester.test(generated_tool)
      ├── LLM generates pytest tests from examples
      ├── TestRunnerTool.run() in sandbox
      ├── Failure: status="test_failed" → STOP
      └── Pass: proceed
      ↓
ToolValidator.validate(generated_tool)
      ├── AST check: extends Tool ABC
      ├── All required methods/properties present
      ├── input_schema is valid JSON Schema
      ├── required_scope contains only valid scope names
      ├── Any error: status="invalid" → STOP
      └── All pass: proceed
      ↓
HarmClassifier.check(generated_code)
      ├── score >= 6: status="blocked" → STOP, log for human review
      └── score < 6: proceed
      ↓
ToolRegistry.register(tool)
      ↓
GitTool: commit generated file to version control
      ↓
status = "active" → tool available to all agents
```

#### Contracts & Invariants

- Tool generation triggers only when `gap.frequency >= MIN_GAP_FREQUENCY` (default 3)
- Generated tool must pass its own auto-generated test suite before registration
- `HarmClassifier` is called **twice**: on the gap description and on the generated code
- Generated tool source committed to git — full audit trail, never untracked files
- Tools with `status != "active"` are stored but not registered — visible at `GET /tools/generated`

#### Implementation Steps

1. Implement `GapDetector.scan()` with embedding-based clustering
2. Implement `ToolGenerator.generate()` with code extraction + syntax check
3. Implement `ToolTester.test()` with auto-generated pytest cases
4. Implement `ToolValidator.validate()` with AST inspection
5. Implement full auto-registration pipeline wired together
6. Schedule `GapDetector.scan()` as daily Celery Beat job

#### Acceptance Criteria

- [ ] 3 `PerformanceReports` mentioning same missing capability cluster into one `ToolGap`
- [ ] Generated tool code follows `Tool ABC` interface (validated by `ToolValidator`)
- [ ] Tool with failing tests stays `status="test_failed"` — not registered
- [ ] `HarmClassifier` score ≥ 6 on generated code blocks registration (`status="blocked"`)

---

### F6.4 Knowledge updater — learning consolidation

> **Tag:** Self-improvement · **Week:** 23, Days 111–115

#### Purpose

Every night, the system distills learnings from the day's execution traces into durable facts in the knowledge graph and vector memory. Contradictory facts trigger a belief revision process rather than silent overwrites. Over time the system builds an accurate, growing institutional knowledge base that makes future tasks faster and cheaper.

#### Inputs

```python
# Triggered by Celery Beat nightly (2:00 AM)
BatchInput {
    date: date          # process traces from this date
    session_ids: list[str] | None   # None = all sessions
}
```

#### Outputs

```python
KnowledgeUpdate {
    batch_date: date
    traces_processed: int
    facts_extracted: int
    new_facts: int               # accepted and added to KG + VectorMemory
    updated_relations: int       # confidence updated on existing relations
    conflicts_detected: int      # contradictions flagged for human review
    deprecated_beliefs: int      # soft-deleted old facts superseded by new evidence
    duration_seconds: float
    cost_usd: float
}
```

#### Fact Extraction Prompt (`prompts/improvement/fact_extract.yaml`)

```yaml
system: |
  Extract factual knowledge triples from the provided text.
  Focus on objective, verifiable facts — not opinions or instructions.
  Return ONLY a JSON array of triples. No preamble. No explanation outside the JSON.

  Triple schema:
  {
    "subject": "entity name",
    "subject_type": "Person|Library|API|Concept|Error|Project|Tool|Service",
    "predicate": "USES|CAUSES|FIXES|DEPENDS_ON|IS_A|HAS_PROPERTY|AUTHORED_BY|PART_OF|SIMILAR_TO",
    "object": "entity name or value",
    "object_type": "Person|Library|API|Concept|Error|Project|Tool|Service|Literal",
    "confidence": 0.0-1.0
  }

  Omit anything with confidence < 0.6.
  Maximum 10 triples per text.

user: |
  Extract facts from this text:
  {text}
```

#### Belief Revision Protocol

```
New fact: "requests USES urllib3"
      ↓
Query KG: does "requests" have a USES relation to anything?
      ├── No existing relation → ACCEPT (add to KG + VectorMemory)
      ├── Existing: "requests USES urllib3" (same) → UPDATE_CONFIDENCE
      └── Existing: "requests USES httpcore" (different object) → CONFLICT
              ↓
         Store BOTH facts with provenance
         Flag FactConflict for human review
         Keep older fact active until human resolves
         Emit log: "knowledge.conflict.detected"
```

#### Contracts & Invariants

- Nightly batch runs at 2:00 AM via Celery Beat — low-priority queue
- Contradictory facts trigger `FactConflict` record — **never** silent overwrite
- Knowledge graph nodes are **soft-deleted** only — `deleted=True` flag, never hard-deleted
- Knowledge added in batch queryable via semantic search within 5 min of batch completion
- `confidence` field updated as weighted average when same fact seen multiple times
- Batch is idempotent — re-running same date produces same result (deduplication by source_id)

#### Implementation Steps

1. Implement `FactExtractor.extract()` with LLM + JSON parsing + validation
2. Implement `BeliefReviser.check()` with KG query + contradiction detection
3. Implement `KnowledgeUpdater.run_batch()` with full pipeline
4. Schedule as Celery Beat task at 2:00 AM daily
5. Expose `GET /knowledge/updates`, `GET /knowledge/conflicts`, `POST /knowledge/conflicts/{id}/resolve`

#### Acceptance Criteria

- [ ] Nightly batch processing 50 traces produces `KnowledgeUpdate` with non-zero `new_facts`
- [ ] Contradictory fact produces `FactConflict` record — existing fact remains active until resolved
- [ ] Knowledge added in batch is retrievable via `VectorMemory.search()` within 5 min
- [ ] Batch is idempotent: re-running same date does not duplicate facts

---

### F6.5 Self-reflection module + meta-learning loop

> **Tag:** Self-improvement · **Week:** 24, Days 116–119

#### Purpose

Once a week, the system examines itself. It aggregates performance data across all goals, identifies **systemic** issues (not just per-goal), proposes new skills and tools, and flags principle updates for human review. This closes the outermost improvement loop — the system reflects on its own architecture and proposes changes to it.

#### Inputs

```python
WeeklyPerformanceSummary {
    week_start: date
    goals_submitted: int
    goals_completed: int
    goals_failed: int
    success_rate: float
    average_cost_usd: float
    total_cost_usd: float
    top_failure_modes: list[tuple[RootCauseCategory, int]]
    worst_skills: list[tuple[str, float]]
    best_skills: list[tuple[str, float]]
    most_common_tool_gaps: list[str]
    cost_trend: str
    knowledge_growth: KnowledgeUpdate
}
```

#### Outputs

```python
MetaReflectionReport {
    id: UUID
    week_start: date
    systemic_issues: list[SystemicIssue]
    proposed_new_skills: list[SkillProposal]
    proposed_principle_updates: list[PrincipleProposal]
    proposed_new_tools: list[ToolProposal]
    overall_assessment: str         # "improving" | "stable" | "degrading"
    flag_for_human_review: bool
    reasoning_trace: ReasoningTrace
    created_at: datetime
}
```

#### Reflection Prompt Design

```python
# Uses Tree-of-Thought with 3 branches to explore different systemic hypotheses
ReasoningRequest(
    question="""
    Analyze the system's performance this week. Generate 3 different hypotheses
    about systemic issues, then select the most evidence-backed one.

    Consider:
    1. Are failure modes clustering around specific skill types or agent types?
    2. Are costs increasing for certain task categories?
    3. Are the same tool gaps appearing repeatedly?
    4. Is knowledge growth keeping pace with task complexity?

    For each systemic issue found, propose a concrete actionable fix.
    """,
    strategy=Strategy.TOT,
    context={
        "summary": summary.model_dump(),
        "recent_perf_reports": recent_reports[:20],
        "skill_version_history": skill_versions,
        "tool_gap_history": tool_gaps,
        "knowledge_update_history": kg_updates
    },
    max_steps=3
)
```

#### Proposal Lifecycle

```
SelfReflection produces proposals
      ↓
ProposalQueue.create(proposal, status=DRAFT)

For NEW_SKILL proposals:
  → SkillRegistry.register_draft(skill_spec)
  → status = PENDING (awaiting human approval to activate)

For PRINCIPLE_UPDATE proposals:
  → Store in ProposalQueue (status = PENDING)
  → NEVER auto-apply
  → Human MUST approve via POST /proposals/{id}/approve

For NEW_TOOL proposals:
  → Hand to ToolGenerator pipeline
  → Goes through full validation + harm check
  → Auto-registers if safe (no human needed for tool creation)

For SYSTEM_CONFIG proposals:
  → status = PENDING
  → Human applies manually
```

#### Contracts & Invariants

- Weekly reflection runs every Sunday at 00:00 via Celery Beat
- Principle update proposals **always** require human approval — never auto-applied
- New skill proposals activate as drafts — agents can optionally use but they're not default
- Report stored in `meta_reflections` table + delivered to configured notification channel
- At least one systemic observation per report — reflection is not skipped for "good" weeks
- `flag_for_human_review = True` if any principle update or high-severity systemic issue found

#### Implementation Steps

1. Implement `WeeklySummarizer.summarize()` from `perf_reports`, `eval_records`, `skill_versions`
2. Implement `SelfReflection.reflect()` using ToT reasoning strategy
3. Implement `ProposalQueue` with Postgres backing and status machine
4. Implement `HumanReviewNotifier.notify()` with Slack/email/webhook dispatch
5. Schedule weekly reflection as Celery Beat job (Sunday midnight)
6. Expose full proposal and reflection API endpoints

#### Acceptance Criteria

- [ ] Weekly job runs on schedule and produces report with ≥ 1 systemic observation
- [ ] Principle update proposal stored as `PENDING` — **not** applied until `POST /proposals/{id}/approve`
- [ ] Report delivered to configured notification channel within 5 min of generation
- [ ] Overall assessment correctly identifies "degrading" when success rate drops > 10% week-over-week

---

## 7. Self-Improvement Loop Architecture

```
                           EXECUTION
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
   goal_complete          skill_invoked          tool_executed
        │                      │                      │
        ▼                      ▼                      ▼
  PerfAnalyzer          EvalStore.save()       EvalStore.save()
  (async, Celery low)   (score recorded)       (result recorded)
        │
        ▼
  PerformanceReport
        │
        ├──────────────────────┐
        ▼                      ▼
  GapDetector            EvalStore
  (daily, Celery low)    (feeds SkillOptimizer)
        │                      │
        ▼                      ▼ (nightly, Celery low)
   ToolGap(freq>=3)      SkillOptimizer (DSPy)
        │                      │
        ▼                      ▼
  ToolGenerator          New skill version
        │                      │
        ▼                      ▼ (24h A/B test)
  validation pipeline    PromotionJob
        │                      │
        ▼                      ▼
  ToolRegistry.register  promote OR rollback
        │
        ▼
        │
  KnowledgeUpdater (nightly 2am)
        │
        ├── FactExtractor → new facts
        ├── BeliefReviser → conflict detection
        └── VectorMemory + KG update
        │
        ▼
  SelfReflection (weekly, Sunday midnight)
        │
        ├── WeeklySummarizer → summary
        ├── ToT reasoning → systemic analysis
        ├── ProposalQueue → proposals
        └── HumanReviewNotifier → report delivered
```

---

## 8. Evaluation Framework

### Eval set format (`.jsonl`)

```jsonl
{"inputs": {"code": "def add(a, b):\n    return a - b", "language": "python", "focus": "quality"}, "expected_outputs": {"issues": [{"type": "logic_error", "description": "subtraction instead of addition"}], "overall_score": 0.3}}
{"inputs": {"code": "def factorial(n):\n    if n <= 1: return 1\n    return n * factorial(n-1)", "language": "python", "focus": "all"}, "expected_outputs": {"issues": [], "overall_score": 0.85}}
```

### Scorer selection guide

| Skill output type                       | Recommended scorer                     | Why                                   |
| --------------------------------------- | -------------------------------------- | ------------------------------------- |
| Exact string match (e.g. function name) | `exact_match`                          | Deterministic, fast, free             |
| Structured JSON with required fields    | `schema_match`                         | Validates structure without semantics |
| Subjective quality (summaries, plans)   | `llm_judge`                            | Semantic quality, flexible criteria   |
| Code correctness                        | `test_runner` (run tests)              | Ground truth — tests pass or fail     |
| Mixed (structured + quality)            | `schema_match` + `llm_judge` (average) | Best coverage                         |

### Eval set maintenance

```
eval_sets/ contains:
  analyze_code_eval.jsonl       50 examples (25 buggy, 25 clean)
  summarize_document_eval.jsonl 30 examples (varied lengths, topics)
  debug_error_eval.jsonl        40 examples (common Python/JS errors)
  generate_tests_eval.jsonl     30 examples (functions with/without edge cases)
  research_topic_eval.jsonl     20 examples (verifiable facts)
  generate_plan_eval.jsonl      20 examples (well-defined goals)

Maintenance rule:
  - Add 5 new examples per eval set after every major system update
  - Remove examples that become trivially easy (score = 1.0 on all versions)
  - Rotate 20% of examples every quarter to prevent overfitting
```

---

## 9. DSPy Optimization Pipeline

### Full configuration

```python
# dspy_config.py
import dspy

class AIOSLanguageModel(dspy.LM):
    """Bridges DSPy to our ModelRouter."""

    def __call__(self, prompt: str | list, **kwargs) -> list[dict]:
        if isinstance(prompt, list):
            # Chat format
            messages = prompt
        else:
            messages = [{"role": "user", "content": prompt}]

        response = asyncio.run(
            model_router.route(TaskType.REASONING).generate(
                prompt=messages[-1]["content"],
                context=messages[:-1]
            )
        )
        # DSPy expects list of completion dicts
        return [{"text": response.text, "finish_reason": "stop"}]

    def basic_request(self, prompt: str, **kwargs) -> dict:
        return {"choices": [{"text": asyncio.run(
            model_router.route(TaskType.FAST).generate(prompt)
        ).text}]}

# Teleprompters (optimizers) available in Phase 6
OPTIMIZERS = {
    "bootstrap_few_shot": lambda metric: dspy.BootstrapFewShot(
        metric=metric,
        max_bootstrapped_demos=4,
        max_labeled_demos=16
    ),
    "mipro": lambda metric: dspy.MIPROv2(
        metric=metric,
        auto="medium",    # "light" | "medium" | "heavy"
        num_threads=4
    ),
    "copro": lambda metric: dspy.COPRO(
        metric=metric,
        depth=3,
        breadth=3
    )
}
```

### When to use which optimizer

| Optimizer          | Use when                                          | Training data needed | Speed  |
| ------------------ | ------------------------------------------------- | -------------------- | ------ |
| `BootstrapFewShot` | Few high-quality examples available               | 10–50 demos          | Fast   |
| `MIPROv2`          | Enough data + want best quality                   | 50+ demos            | Slow   |
| `COPRO`            | Want instruction optimization (not just few-shot) | 20+ demos            | Medium |

**Phase 6 defaults to `BootstrapFewShot`** — fastest, works with minimum data. Graduate to `MIPROv2` once eval sets have 50+ examples (typically after 2–3 months of operation).

---

## 10. Data Models & Schemas

### New Postgres tables (Phase 6)

```sql
-- Evaluation records (per skill invocation)
CREATE TABLE eval_records (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_name      TEXT        NOT NULL,
    skill_version   TEXT        NOT NULL,
    input_hash      TEXT        NOT NULL,
    inputs          JSONB       NOT NULL,
    expected_outputs JSONB,
    actual_outputs  JSONB       NOT NULL,
    score           FLOAT,
    scorer          TEXT,
    latency_ms      INTEGER,
    cost_usd        FLOAT,
    agent_type      TEXT,
    session_id      UUID,
    goal_id         UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON eval_records (skill_name, created_at DESC);
CREATE INDEX ON eval_records (skill_name, skill_version, score);

-- Performance reports (per completed goal)
CREATE TABLE perf_reports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_id         UUID REFERENCES goals(id),
    session_id      UUID,
    outcome         TEXT        NOT NULL,
    weak_steps      JSONB       NOT NULL DEFAULT '[]',
    root_causes     JSONB       NOT NULL DEFAULT '[]',
    suggested_improvements JSONB NOT NULL DEFAULT '[]',
    total_cost_usd  FLOAT,
    wall_clock_s    FLOAT,
    fix_iterations  INTEGER     DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON perf_reports (goal_id);
CREATE INDEX ON perf_reports (session_id, created_at DESC);
CREATE INDEX ON perf_reports (outcome, created_at DESC);

-- Skill versions (full history)
CREATE TABLE skill_versions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_name      TEXT        NOT NULL,
    version         TEXT        NOT NULL,
    spec_yaml       TEXT        NOT NULL,
    prompt_diff     TEXT,
    eval_score      FLOAT,
    status          TEXT        NOT NULL DEFAULT 'active',  -- active | deprecated | draft
    optimization_method TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deprecated_at   TIMESTAMPTZ,
    UNIQUE (skill_name, version)
);
CREATE INDEX ON skill_versions (skill_name, created_at DESC);

-- Tool gaps (detected capability gaps)
CREATE TABLE tool_gaps (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    description     TEXT        NOT NULL,
    example_inputs  JSONB       NOT NULL DEFAULT '[]',
    example_outputs JSONB       NOT NULL DEFAULT '[]',
    frequency       INTEGER     NOT NULL DEFAULT 1,
    sessions_affected TEXT[]    NOT NULL DEFAULT '{}',
    status          TEXT        NOT NULL DEFAULT 'detected', -- detected | generating | active | rejected
    generated_tool_name TEXT,
    first_detected  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_detected   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Generated tools (runtime-created tools)
CREATE TABLE generated_tools (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            TEXT        NOT NULL UNIQUE,
    file_path       TEXT        NOT NULL,
    gap_id          UUID REFERENCES tool_gaps(id),
    status          TEXT        NOT NULL DEFAULT 'draft',
    harm_score      INTEGER,
    test_result     JSONB,
    validation_errors JSONB     DEFAULT '[]',
    git_commit_sha  TEXT,
    registered_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Fact conflicts (contradictions in knowledge graph)
CREATE TABLE fact_conflicts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fact_a          JSONB       NOT NULL,
    fact_b          JSONB       NOT NULL,
    session_id      UUID,
    resolved        BOOLEAN     NOT NULL DEFAULT FALSE,
    resolution      TEXT,
    resolved_by     TEXT,
    detected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

-- Proposals (awaiting human review)
CREATE TABLE proposals (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type            TEXT        NOT NULL,  -- new_skill | principle_update | new_tool | system_config
    content         JSONB       NOT NULL,
    rationale       TEXT        NOT NULL,
    status          TEXT        NOT NULL DEFAULT 'draft',  -- draft | pending | approved | rejected
    source          TEXT,                  -- meta_reflection_id or manual
    requires_human  BOOLEAN     NOT NULL DEFAULT TRUE,
    reviewed_by     TEXT,
    review_note     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at     TIMESTAMPTZ
);
CREATE INDEX ON proposals (status, type, created_at DESC);

-- Meta-reflection reports (weekly)
CREATE TABLE meta_reflections (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    week_start      DATE        NOT NULL UNIQUE,
    systemic_issues JSONB       NOT NULL DEFAULT '[]',
    proposals       JSONB       NOT NULL DEFAULT '[]',
    overall_assessment TEXT     NOT NULL,
    flag_for_human  BOOLEAN     NOT NULL DEFAULT FALSE,
    reasoning_trace JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Knowledge update batch results
CREATE TABLE knowledge_update_batches (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_date      DATE        NOT NULL UNIQUE,
    traces_processed INTEGER    NOT NULL DEFAULT 0,
    facts_extracted INTEGER     NOT NULL DEFAULT 0,
    new_facts       INTEGER     NOT NULL DEFAULT 0,
    updated_relations INTEGER   NOT NULL DEFAULT 0,
    conflicts_detected INTEGER  NOT NULL DEFAULT 0,
    duration_seconds FLOAT,
    cost_usd        FLOAT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### New API endpoints (Phase 6)

```
# Performance analysis
GET  /perf/reports                    List PerformanceReports (filter: goal_id, outcome, since)
GET  /perf/reports/{id}               Single PerformanceReport

# Skill optimization
GET  /skills/{name}/versions          Full version history with eval scores
GET  /skills/{name}/eval              Latest eval results
POST /skills/{name}/optimize          Manually trigger optimization
GET  /skills/ab-tests                 Active A/B tests

# Tool generation
GET  /tools/gaps                      List detected ToolGaps
GET  /tools/generated                 List generated tools with status
POST /tools/gaps/{id}/generate        Manually trigger tool generation
GET  /tools/generated/{name}          Tool detail + test results

# Knowledge management
GET  /knowledge/updates               List KnowledgeUpdate batch results
GET  /knowledge/conflicts             List unresolved FactConflicts
POST /knowledge/conflicts/{id}/resolve  Human resolves conflict
GET  /knowledge/stats                 Graph node/edge counts by type

# Self-reflection
GET  /reflection/latest               Most recent MetaReflectionReport
GET  /reflection/history              All weekly reports
GET  /proposals                       List proposals (filter: status, type)
POST /proposals/{id}/approve          Approve a proposal
POST /proposals/{id}/reject           Reject with reason

# Eval framework
GET  /evals/sets                      List available eval sets
POST /evals/run/{skill_name}          Manually run eval on a skill
GET  /evals/scores/{skill_name}       Score trend over time
```

---

## 11. Technology Stack Additions

| Component               | Purpose                       | Why added in Phase 6                   |
| ----------------------- | ----------------------------- | -------------------------------------- |
| **DSPy**                | Automatic prompt optimization | BootstrapFewShot for skill improvement |
| **ast** (stdlib)        | Tool validation               | Parse generated code without execution |
| **statistics** (stdlib) | Score comparison              | A/B test promotion decision            |
| **smtplib** (stdlib)    | Email notifications           | Meta-reflection report delivery        |
| **Jinja2**              | Prompt template rendering     | Tool generation + skill templates      |

```toml
# Add to pyproject.toml
dspy-ai = "^2.4"
jinja2 = "^3.1"         # likely already present; confirm

# DSPy requires:
# openai >= 1.0 (already present)
# anthropic >= 0.18 (already present)
```

### No new infrastructure services required

Phase 6 runs entirely on the infrastructure from Phases 1–5:

- Postgres (all new tables)
- Redis (A/B routing, skill caching)
- Qdrant (knowledge vector storage)
- Neo4j (knowledge graph)
- Celery (optimization + batch jobs)
- Celery Beat (nightly + weekly schedules)

---

## 12. Self-Improvement Demo

At the end of Week 24, this demo must run end-to-end. It demonstrates the full improvement flywheel.

### Setup: seed poor performance

```python
# Seed 15 low-quality analyze_code skill executions
# (simulates early, unoptimized skill behavior)
for i in range(15):
    result = await skill_invoker.execute("analyze_code", version="1.0.0", inputs={
        "code": SEED_CODE_SAMPLES[i],
        "language": "python",
        "focus": "quality"
    })
    # Force low score by comparing against ground truth
    score = await scorer.llm_judge(result.outputs, SEED_EXPECTED[i], criteria="issue detection accuracy")
    eval_store.save(EvalRecord(..., score=score))  # scores: 0.35–0.55

# Seed 3 PerformanceReports with MISSING_TOOL: "PDF document parsing"
for i in range(3):
    perf_store.save(PerformanceReport(
        root_causes=[RootCause(category=RootCauseCategory.MISSING_TOOL,
                              description="No tool available to parse PDF documents")],
        suggested_improvements=[Improvement(action="create_tool",
                                            rationale="PDF parsing needed 3 sessions")]
    ))
```

### Expected flywheel execution

```
CYCLE 1: Skill optimization (within 24h of seeding)

  Night 1 - Nightly optimization job runs:
    TraceFilter: selects 10 high-score analyze_code demos (none yet from seed)
    → InsufficientDataError: need 10 demos with score >= 0.8, have 0
    → Skip optimization this cycle (correct behavior)

  After 5 more successful executions accumulate (score >= 0.8):
    TraceFilter: 10 good demos available
    SkillOptimizer.optimize("analyze_code", "1.0.0"):
      → DSPy BootstrapFewShot runs
      → New prompt generated (version 1.1.0)
      → Registered as candidate
    ABRouter: 50/50 traffic split begins

  24h later - PromotionJob runs:
    baseline score (v1.0.0): 0.44
    candidate score (v1.1.0): 0.61
    → Promote v1.1.0
    log: "skill.promoted" improvement=+0.17

CYCLE 2: Tool generation (within 24h of seeding 3 reports)

  Daily GapDetector runs:
    3 reports with MISSING_TOOL "PDF parsing" → cluster into 1 ToolGap(frequency=3)
    HarmClassifier.check("PDF document parsing capability") → score=1 (safe)

  ToolGenerator.generate(gap):
    LLM generates: pdf_parser_tool.py (uses pypdf library)
    Syntax check: pass

  ToolTester.test():
    Auto-generates 4 pytest tests
    TestRunnerTool.run() → {passed: 4, failed: 0}

  ToolValidator.validate():
    Extends Tool ABC: ✓
    All methods present: ✓
    input_schema valid: ✓
    required_scope valid: ✓ (FILESYSTEM_READ)

  HarmClassifier.check(generated_code) → score=1 (safe)

  ToolRegistry.register("pdf_parser_tool")
  GitTool.commit("feat: Auto-generate pdf_parser_tool (gap: PDF parsing)")
  status → "active"

  log: "tool.generated.registered" tool=pdf_parser_tool gap_frequency=3

CYCLE 3: Knowledge consolidation (nightly 2:00 AM)

  KnowledgeUpdater.run_batch():
    50 reasoning traces processed
    Facts extracted: 87
    New facts added: 61
      e.g. "pypdf PART_OF pdf_parser_tool"
           "pdf_parser_tool FIXES pdf_parsing_gap"
           "analyze_code IS_A skill"
           "BootstrapFewShot IMPROVES analyze_code"
    Conflicts: 0
    Duration: 18.4s

CYCLE 4: Meta-reflection (Sunday midnight)

  WeeklySummarizer.summarize():
    goals_completed: 28
    goals_failed: 4
    success_rate: 0.875
    top_failure_modes: [(SKILL_QUALITY, 3), (MISSING_TOOL, 1)]
    worst_skills: [("generate_tests", 0.52)]
    cost_trend: "stable"

  SelfReflection.reflect() [ToT, 3 branches]:
    Branch 1: "generate_tests skill quality is the primary bottleneck"
      Evidence: 3 failures attributed to SKILL_QUALITY on generate_tests
      Score: 0.89
    Branch 2: "Planning efficiency could be improved"
      Evidence: average task graphs have 6 tasks; 4 would suffice
      Score: 0.61
    Branch 3: "Cost optimization needed for research tasks"
      Evidence: ResearchAgent uses REASONING model for simple lookups
      Score: 0.55
    Selected: Branch 1

  MetaReflectionReport:
    systemic_issues: [{
      "category": "skill_quality",
      "description": "generate_tests skill producing incomplete test coverage",
      "severity": "medium",
      "recommended_action": "Trigger optimization for generate_tests"
    }]
    proposed_new_skills: [{
      "name": "generate_integration_tests",
      "description": "Skill for generating integration tests, not just unit tests",
      "rationale": "3 failures where unit tests passed but integration failed"
    }]
    overall_assessment: "improving"  # success rate up from 0.82 last week
    flag_for_human_review: False

  HumanReviewNotifier.notify() → Slack message sent
  log: "self_reflection.report.completed" week=2025-W04 assessment=improving
```

### Expected system state after full demo

```
GET /skills/analyze_code/versions
{
  "versions": [
    {"version": "1.0.0", "eval_score": 0.44, "status": "deprecated"},
    {"version": "1.1.0", "eval_score": 0.61, "status": "active", "optimization": "BootstrapFewShot"}
  ]
}

GET /tools/generated
[
  {
    "name": "pdf_parser_tool",
    "status": "active",
    "gap_description": "PDF document parsing",
    "gap_frequency": 3,
    "test_result": {"passed": 4, "failed": 0},
    "registered_at": "2025-01-20T14:32:11Z"
  }
]

GET /knowledge/stats
{
  "total_entities": 147,
  "total_relations": 312,
  "new_this_week": 61,
  "conflicts_pending": 0
}

GET /reflection/latest
{
  "week_start": "2025-01-13",
  "overall_assessment": "improving",
  "systemic_issues": 1,
  "proposals_pending": 1,
  "flag_for_human_review": false
}
```

### Phase 6 capability matrix

| Capability                                 | Status | Notes                                 |
| ------------------------------------------ | ------ | ------------------------------------- |
| Attribute failures to root causes          | ✅ Yes | PerfAnalyzer + RootCauseClassifier    |
| Optimize skill prompts automatically       | ✅ Yes | DSPy BootstrapFewShot + A/B test      |
| Detect and create missing tools            | ✅ Yes | GapDetector + ToolGenerator pipeline  |
| Consolidate learnings nightly              | ✅ Yes | KnowledgeUpdater + BeliefReviser      |
| Weekly systemic self-analysis              | ✅ Yes | SelfReflection + MetaReflectionReport |
| Propose principle updates for human review | ✅ Yes | ProposalQueue (never auto-applies)    |
| Improve without human intervention         | ✅ Yes | All cycles except principle updates   |
| Compound improvement over time             | ✅ Yes | Each cycle feeds the next             |

---

## 13. Risk Register

| Risk                                        | Level     | Description                                                                               | Mitigation                                                                                                                                                                                                                        |
| ------------------------------------------- | --------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DSPy optimizer overfits to eval set         | 🔴 High   | Optimized prompt scores high on eval set but degrades on production traffic               | Rotate 20% of eval examples quarterly. Compare A/B test scores (production) not just eval scores before promoting. Require both eval AND A/B improvement.                                                                         |
| Tool generator produces unsafe code         | 🔴 High   | LLM generates code that, when executed, causes harm despite passing validation            | HarmClassifier called on gap description AND generated code. AST validation catches dangerous imports (`os.system`, `subprocess` with shell=True). Sandboxed test execution. All generated code committed to git for human audit. |
| Belief revision infinite loop               | 🟡 Medium | Two facts contradict each other repeatedly; each nightly run re-detects the same conflict | Deduplication: `FactConflict` keyed by `(subject, predicate, fact_a_object, fact_b_object)`. Existing unresolved conflict suppresses new detection of same pair.                                                                  |
| SkillOptimizer triggered too early          | 🟡 Medium | Optimization runs with < 10 demos; produces noisy or degraded result                      | `InsufficientDataError` guard: hard minimum 10 demos with score >= 0.8. Configurable via `MIN_OPTIMIZATION_DEMOS` env var. Log skip with demo count.                                                                              |
| Meta-reflection report notification failure | 🟡 Medium | Slack/email delivery fails silently; operator misses critical proposals                   | Retry notification 3× with backoff. Store delivery status in `meta_reflections.notification_status`. Expose `GET /reflection/latest` as fallback for operators checking manually.                                                 |
| Proposal approval bottleneck                | 🟢 Low    | Proposals accumulate faster than human can review; queue grows unbounded                  | Cap proposal queue at 20 `PENDING` items. Auto-expire proposals older than 30 days (move to `REJECTED` with reason "expired"). Weekly summary includes pending proposal count.                                                    |
| DSPy API changes between versions           | 🟢 Low    | DSPy public API changes frequently between minor versions                                 | Pin exact DSPy version in `pyproject.toml`. Integration tests run against pinned version in CI. Review DSPy changelog before any version bump.                                                                                    |

---

## 14. Definition of Done

Phase 6 is complete when **all nine** conditions below are true:

- [ ] All 16 acceptance criteria pass in CI (`pytest -m acceptance -k phase6`)
- [ ] Skill optimization demo: `analyze_code` v1.1.0 promoted with measurable score improvement over v1.0.0
- [ ] Tool generation demo: 3 seeded gap reports trigger generation → `pdf_parser_tool` registered as `active`
- [ ] Belief revision: contradictory fact creates `FactConflict` record — existing fact not overwritten
- [ ] Knowledge batch: 50 traces processed → `KnowledgeUpdate` with non-zero `new_facts` and retrievable within 5 min
- [ ] Self-reflection: weekly report delivered to notification channel; principle proposal stays `PENDING` without approval
- [ ] Safety: generated tool with `subprocess(shell=True)` pattern blocked at validation stage
- [ ] DSPy guard: optimization with < 10 demos raises `InsufficientDataError`, does not produce degraded skill
- [ ] Test coverage ≥ 80% across all Phase 6 modules (`improvement/`)

> When all nine conditions above are true, **Phase 6 is complete and the Cognitive AI OS is feature-complete**.
>
> The system is now a persistent, autonomous, self-improving cognitive runtime capable of:
> coding · research · planning · automation · tool creation · learning · multi-agent collaboration

---

## Final System Architecture Summary

```
Phase 1  Foundation Core         Model router · Tool executor · Memory (T1+T2) · Safety gate · API · Secrets
Phase 2  Cognitive Brain         Identity · Principles · Reasoning (CoT/ToT/ReAct) · Goals · Planning · Scheduling
Phase 3  Agent Orchestration     5 agent types · LangGraph workflows · Collaboration bus · Skill system · Monitor
Phase 4  Coding Environment      Docker sandbox · Git workflow · Browser · Test runner · Code quality · Full CodingAgent
Phase 5  Persistent Runtime      Event loop · Celery workers · Vector memory · Knowledge graph · OTel · Debug console
Phase 6  Self-Improvement        Perf analyzer · DSPy optimizer · Tool generator · Knowledge updater · Meta-reflection

Total:   6 phases · 24 weeks · 32 features · 180 tasks · 101 acceptance tests
```

---

_Cognitive AI OS — Phase 6 Self-Improvement · Detailed implementation plan_
