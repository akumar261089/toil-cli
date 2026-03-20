# Phase 2: Cognitive Brain — Comprehensive Product Blueprint

> **Cognitive AI OS** · Product Planning Architecture Document · Version 1.0

---

## Table of Contents

1. [Problem Definition](#1-problem-definition)
2. [Target Users & Personas](#2-target-users--personas)
3. [Product Vision](#3-product-vision)
4. [Feature Classification](#4-feature-classification)
5. [Functional Requirements](#5-functional-requirements)
6. [Non-Functional Requirements](#6-non-functional-requirements)
7. [AI Agent Design](#7-ai-agent-design)
8. [System Architecture](#8-system-architecture)
9. [UX Flow & User Journeys](#9-ux-flow--user-journeys)
10. [Data Model & Flow](#10-data-model--flow)
11. [Implementation Roadmap](#11-implementation-roadmap)
12. [Definition of Done](#12-definition-of-done)
13. [Risk Assessment & Mitigation](#13-risk-assessment--mitigation)
14. [API Contract Specifications](#14-api-contract-specifications)
15. [Testing Strategy](#15-testing-strategy)

---

## 1. Problem Definition

### 1.1 Current State (Post-Phase 1)

The AI OS currently operates as a **reactive tool runtime** with the following capabilities:
- Receives natural language goals via HTTP API
- Routes tasks to appropriate LLMs with cost control
- Executes tools (bash, file, web, HTTP) with safety gating
- Persists memory across calls in two-tier storage
- Streams results via SSE in real-time

### 1.2 Problem Statement

**The system lacks cognitive capabilities:**

1. **No Goal Understanding**: It processes prompts but doesn't understand high-level goals, priorities, or conflicts between competing objectives
2. **No Structured Planning**: It responds to each prompt independently without decomposing complex goals into executable task graphs
3. **No Reasoning Transparency**: Model outputs are opaque black boxes with no traceable reasoning steps
4. **No Dependency Awareness**: Tasks execute sequentially without understanding which can run in parallel vs. which must wait
5. **No Identity Consistency**: Each interaction is stateless regarding system identity, principles, and behavioral constraints

### 1.3 Success Criteria

Phase 2 succeeds when the system can:
- Accept a complex goal like "Build a REST API for stock analysis" and autonomously decompose it into 5+ dependent tasks
- Explain its reasoning process through queryable reasoning traces
- Detect and resolve conflicts between simultaneous goals
- Schedule tasks respecting dependencies while maximizing parallel execution
- Maintain consistent identity and principles across all interactions

---

## 2. Target Users & Personas

### 2.1 Primary Persona: AI System Architect

**Name**: Dr. Sarah Chen
**Role**: Lead AI Engineer at a mid-size tech company
**Goal**: Build autonomous AI systems that can handle complex, multi-step workflows

**Pain Points**:
- Current AI systems require constant hand-holding for multi-step tasks
- No visibility into why AI makes certain decisions
- Difficult to coordinate multiple AI processes without conflicts

**Needs**:
- Transparent reasoning traces for debugging
- Goal conflict detection before execution
- Automatic task decomposition and scheduling

### 2.2 Secondary Persona: DevOps Automation Engineer

**Name**: Marcus Rodriguez
**Role**: Platform Engineer
**Goal**: Automate infrastructure and deployment workflows

**Pain Points**:
- Deployment scripts fail unpredictably when dependencies aren't respected
- No way to visualize task execution order
- Hard to debug why parallel tasks failed

**Needs**:
- Clear dependency graphs with visualization
- Retry logic with exponential backoff
- Task status tracking with cascade failure handling

### 2.3 Tertiary Persona: AI Researcher

**Name**: Dr. Emily Watson
**Role**: AI Safety Researcher
**Goal**: Study and improve AI reasoning and decision-making

**Pain Points**:
- Can't compare different reasoning strategies (CoT vs ReAct vs ToT)
- No principled way to constrain AI behavior
- Limited observability into goal management

**Needs**:
- Configurable reasoning strategies
- Principle-based behavior constraints
- Rich observability and tracing

---

## 3. Product Vision

### 3.1 End State Description

By the end of Phase 2, the AI OS transforms from a **reactive tool runtime** into a **proactive cognitive planning system**.

**The system becomes an "AI Planner" that:**

1. **Understands Goals**: Accepts high-level objectives and maintains them in a priority-managed goal queue
2. **Reasons Transparently**: Uses configurable reasoning strategies (CoT, ToT, ReAct) with full traceability
3. **Plans Autonomously**: Decomposes goals into task graphs with dependency resolution
4. **Schedules Intelligently**: Executes tasks respecting dependencies while maximizing parallelism
5. **Acts Principled**: Enforces behavioral constraints through principle evaluation before every action

### 3.2 Key Differentiators

| Capability | Phase 1 (Current) | Phase 2 (Vision) |
|------------|-------------------|------------------|
| Goal Handling | Single prompt processing | Multi-goal priority queue with conflict detection |
| Reasoning | Opaque model output | Traceable CoT/ToT/ReAct with confidence scores |
| Planning | None | Automatic decomposition into task graphs |
| Execution | Sequential | Parallel batching with dependency resolution |
| Identity | Stateless | Persistent identity with principle enforcement |

### 3.3 The "Wow" Factor

**Demo Scenario**: User submits "Build a REST API for stock analysis"

**System Response**:
```
Goal accepted: "Build a REST API for stock analysis"
Priority: NORMAL (computed: 0.72)

Decomposed into 5 tasks:
  T1: Research stock data APIs [READY]
  T2: Design API schema [BLOCKED → T1]
  T3: Implement FastAPI service [BLOCKED → T2]
  T4: Write tests [BLOCKED → T3]
  T5: Create Dockerfile [BLOCKED → T3]

Execution Schedule:
  Batch 1: [T1] (parallel: 1)
  Batch 2: [T2] (parallel: 1)
  Batch 3: [T3, T5] (parallel: 2)
  Batch 4: [T4] (parallel: 1)

Estimated completion: 8 minutes
Reasoning trace: /reasoning/goal_123
```

---

## 4. Feature Classification

### 4.1 Core Features (MVP - Must Have)

| Feature | Description | Priority |
|---------|-------------|----------|
| **F2.1 Identity & Principles Engine** | System identity management with immutable runtime principles | P0 |
| **F2.2 Reasoning Engine** | Multi-strategy reasoning (CoT, ToT, ReAct) with trace persistence | P0 |
| **F2.3 Goal Manager** | Priority queue with conflict detection and status lifecycle | P0 |
| **F2.4 Task Decomposer** | Goal-to-task decomposition with dependency graph generation | P0 |
| **F2.5 Task Scheduler** | DAG-based scheduling with parallel batching and retry logic | P0 |

### 4.2 Advanced Features (Phase 2 Enhancement)

| Feature | Description | Priority |
|---------|-------------|----------|
| **F2.6 Context Manager** | Cross-goal context sharing and memory optimization | P1 |
| **F2.7 Goal Templates** | Pre-defined goal patterns for common workflows | P1 |
| **F2.8 Schedule Visualization** | Mermaid diagram generation for execution plans | P1 |

### 4.3 Future Features (Phase 3+)

| Feature | Description | Target Phase |
|---------|-------------|--------------|
| **F2.9 Multi-Agent Coordination** | Goal distribution across agent teams | Phase 3 |
| **F2.10 Learning from Plans** | Improve decomposition based on past executions | Phase 6 |
| **F2.11 Predictive Scheduling** | ML-based duration estimation | Phase 5 |

---

## 5. Functional Requirements

### 5.1 Identity & Principles (FR-01 to FR-08)

**FR-01**: The system SHALL load identity from `config/identity.yaml` at startup
**FR-02**: The identity SHALL be immutable at runtime (read-only after load)
**FR-03**: The identity SHALL be injected into every model call as context
**FR-04**: The system SHALL load principles from `config/principles.yaml` at startup
**FR-05**: Each principle SHALL have: id, statement, severity (BLOCK/WARN/LOG), and evaluation function
**FR-06**: Principles SHALL be evaluated before every tool execution
**FR-07**: BLOCK severity principles SHALL halt execution and return error
**FR-08**: Principle violations SHALL be logged with context for audit

### 5.2 Reasoning Engine (FR-09 to FR-18)

**FR-09**: The system SHALL support three reasoning strategies: Chain-of-Thought (CoT), Tree-of-Thought (ToT), and ReAct
**FR-10**: Strategy selection SHALL be configurable per-request or use auto-selection
**FR-11**: CoT SHALL produce linear reasoning traces with ≥4 steps for 5-step problems
**FR-12**: ToT SHALL explore multiple reasoning paths and prune within 3 iterations
**FR-13**: ReAct SHALL interleave reasoning and action steps
**FR-14**: Each reasoning step SHALL include: content, confidence score, timestamp, and strategy used
**FR-15**: Reasoning traces SHALL be persisted to session memory (Tier 2)
**FR-16**: Confidence scores SHALL be extracted from model output where available
**FR-17**: Reasoning traces SHALL be queryable via API within 100ms
**FR-18**: Strategy performance SHALL be tracked for future optimization

### 5.3 Goal Manager (FR-19 to FR-30)

**FR-19**: The system SHALL accept goals via `POST /goals/submit` with natural language description
**FR-20**: Each goal SHALL have: id, description, user_priority (1-10), deadline, status, and computed_priority
**FR-21**: Computed priority SHALL be calculated as: `user_priority × urgency_factor × age_boost`
**FR-22**: Urgency SHALL be derived from deadline (closer = higher urgency)
**FR-23**: Goals SHALL be stored in a priority queue backed by Redis sorted sets
**FR-24**: Goal status SHALL support: PENDING, ACTIVE, BLOCKED, COMPLETED, CANCELLED, CONFLICTED
**FR-25**: The system SHALL detect conflicts between simultaneous goals using FAST model
**FR-26**: Conflict detection SHALL complete within 500ms
**FR-27**: Conflicting goals SHALL be marked as CONFLICTED and require resolution
**FR-28**: Goal cancellation SHALL cascade to mark dependent goals as BLOCKED
**FR-29**: Goals SHALL persist to PostgreSQL for durability
**FR-30**: Goal queries SHALL support filtering by status, priority range, and date range

### 5.4 Task Decomposer (FR-31 to FR-42)

**FR-31**: The system SHALL decompose goals into tasks using LLM-based decomposition
**FR-32**: Each task SHALL have: id, goal_id, description, input_schema, output_schema, tool_hints, agent_type, estimated_duration
**FR-33**: Tasks SHALL be organized in a directed acyclic graph (DAG)
**FR-34**: Task dependencies SHALL be explicitly declared (task A depends on task B)
**FR-35**: The system SHALL detect circular dependencies and reject them with error
**FR-36**: Circular dependency detection SHALL complete within 100ms for 50-node graphs
**FR-37**: The system SHALL compute critical path through the task graph
**FR-38**: Critical path computation SHALL match manual calculation on 10-node test graphs
**FR-39**: Decomposition SHALL use ReAct loop for refinement (decompose → validate → refine)
**FR-40**: A goal like "Build web scraper" SHALL decompose into ≥4 tasks
**FR-41**: Task graphs SHALL be serializable to JSONB for persistence
**FR-42**: Task graphs SHALL support visualization export (Mermaid format)

### 5.5 Task Scheduler (FR-43 to FR-54)

**FR-43**: The system SHALL generate execution schedules from task graphs
**FR-44**: Schedules SHALL use level-order DAG traversal for batching
**FR-45**: Independent tasks (same level, no dependencies) SHALL execute in parallel
**FR-46**: Task ready events SHALL be emitted to `asyncio.Queue` for execution
**FR-47**: The scheduler SHALL support retry logic with exponential backoff
**FR-48**: Retry policy SHALL be: 2 retries with backoff 1s, 2s, 4s
**FR-49**: Failed tasks after retries SHALL mark dependent tasks as BLOCKED
**FR-50**: Task status SHALL be tracked: PENDING, READY, RUNNING, COMPLETED, FAILED, BLOCKED
**FR-51**: Status changes SHALL trigger schedule recomputation within 200ms
**FR-52**: The system SHALL support deadline-aware scheduling with APScheduler
**FR-53**: Schedule queries SHALL return ordered batches with estimated start times
**FR-54**: Schedule visualization endpoint SHALL return Mermaid diagram syntax

---

## 6. Non-Functional Requirements

### 6.1 Performance (NFR-01 to NFR-08)

**NFR-01**: Reasoning trace queries SHALL complete within 100ms P99
**NFR-02**: Goal priority sorting SHALL handle 10 simultaneous goals with correct ordering
**NFR-03**: Conflict detection SHALL complete within 500ms P99
**NFR-04**: Circular dependency detection SHALL complete within 100ms for 50-node graphs
**NFR-05**: Critical path computation SHALL complete within 50ms for 10-node graphs
**NFR-06**: Schedule recomputation SHALL complete within 200ms of status change
**NFR-07**: Principle evaluation SHALL add <10ms latency to tool execution
**NFR-08**: Identity injection SHALL add <5ms to model call setup

### 6.2 Reliability (NFR-09 to NFR-14)

**NFR-09**: Goal state SHALL be durable (survive process restart) via PostgreSQL persistence
**NFR-10**: Task graph state SHALL be recoverable after system failure
**NFR-11**: Reasoning traces SHALL not be lost on system crash
**NFR-12**: Scheduler SHALL handle worker failures gracefully with task reassignment
**NFR-13**: Principle violations SHALL never be silently ignored
**NFR-14**: Identity SHALL be consistent across all model calls in a session

### 6.3 Scalability (NFR-15 to NFR-20)

**NFR-15**: Goal queue SHALL support 1000 active goals
**NFR-16**: Task graphs SHALL support up to 500 nodes per goal
**NFR-17**: Reasoning traces SHALL be retained for 30 days with automatic cleanup
**NFR-18**: System SHALL support 100 concurrent reasoning operations
**NFR-19**: Priority queue operations SHALL scale linearly with goal count
**NFR-20**: Schedule computation SHALL complete within 1s for 100-task graphs

### 6.4 Security (NFR-21 to NFR-25)

**NFR-21**: Principles SHALL be immutable at runtime to prevent tampering
**NFR-22**: Identity configuration SHALL require admin privileges to modify
**NFR-23**: Goal data SHALL be isolated by user_id (multi-tenant)
**NFR-24**: Reasoning traces SHALL not contain sensitive secret values
**NFR-25**: Principle evaluation SHALL be isolated from user-controlled code

### 6.5 Observability (NFR-26 to NFR-30)

**NFR-26**: All reasoning steps SHALL be logged with correlation IDs
**NFR-27**: Goal lifecycle events SHALL emit metrics (promoted, completed, failed, conflicted)
**NFR-28**: Task execution SHALL be traceable through OpenTelemetry spans
**NFR-29**: Principle violations SHALL generate security audit events
**NFR-30**: Schedule performance SHALL be measurable (wait time, execution time, parallelism)

---

## 7. AI Agent Design

### 7.1 Agent Overview

Phase 2 introduces **cognitive agents** that operate within the AI OS runtime. These are not standalone agents but specialized reasoning modules.

### 7.2 Agent: Reasoning Strategist

**Role**: Selects and executes appropriate reasoning strategy
**Goal**: Produce high-quality reasoning traces with optimal strategy selection

**Capabilities**:
- Analyze problem type and select CoT/ToT/ReAct
- Execute chosen strategy with model calls
- Extract and normalize confidence scores
- Persist traces to memory

**Input**: `ReasoningRequest { problem: str, context: dict, preferred_strategy: Optional[str] }`
**Output**: `ReasoningResult { trace: ReasoningTrace, answer: str, confidence: float, strategy_used: str }`

**Tools**:
- `model_router.generate()` - For reasoning steps
- `memory.set()` - For trace persistence
- `confidence_extractor.parse()` - For score extraction

**Definition of Done**:
- [ ] All three strategies implemented and tested
- [ ] Auto-selection logic based on problem characteristics
- [ ] Confidence extraction working for supported models
- [ ] Trace persistence to Tier 2 memory

### 7.3 Agent: Goal Decomposer

**Role**: Breaks high-level goals into executable task graphs
**Goal**: Produce valid, dependency-resolved task graphs

**Capabilities**:
- Parse natural language goals
- Generate task list with dependencies
- Validate graph (cycle detection)
- Refine through ReAct loop

**Input**: `Goal { id: str, description: str, constraints: dict }`
**Output**: `TaskGraph { nodes: List[Task], edges: List[Dependency], critical_path: List[str] }`

**Tools**:
- `model_router.generate()` - For decomposition
- `graph_validator.check_cycles()` - For validation
- `critical_path.compute()` - For path analysis

**Definition of Done**:
- [ ] Decomposes "Build web scraper" into ≥4 tasks
- [ ] Cycle detection rejects invalid graphs
- [ ] Critical path matches manual calculation
- [ ] ReAct refinement loop operational

### 7.4 Agent: Conflict Detector

**Role**: Identifies conflicts between simultaneous goals
**Goal**: Prevent resource contention and contradictory objectives

**Capabilities**:
- Compare goal descriptions for semantic conflict
- Use FAST model for efficient similarity scoring
- Generate conflict reports with resolution suggestions

**Input**: `List[Goal] { active goals }`
**Output**: `ConflictReport { conflicts: List[Conflict], severity: str, suggestions: List[str] }`

**Tools**:
- `fast_model.encode()` - For semantic embeddings
- `similarity.compute()` - For conflict scoring

**Definition of Done**:
- [ ] Detects conflicting goals within 500ms
- [ ] Generates actionable conflict reports
- [ ] Integrates with GoalManager for status updates

### 7.5 Agent: Task Scheduler

**Role**: Manages task execution order and parallelization
**Goal**: Maximize throughput while respecting dependencies

**Capabilities**:
- Level-order DAG traversal
- Batch independent tasks for parallel execution
- Handle retries with exponential backoff
- Cascade status changes to dependents

**Input**: `TaskGraph { nodes, edges }`
**Output**: `ExecutionSchedule { batches: List[Batch], estimated_duration: int }`

**Tools**:
- `networkx.topological_sort()` - For ordering
- `asyncio.Queue` - For task distribution
- `apscheduler` - For deadline triggers

**Definition of Done**:
- [ ] Independent tasks execute in parallel
- [ ] Failed tasks trigger retry logic (2 retries)
- [ ] Failed → BLOCKED cascade works correctly
- [ ] Schedule recomputes within 200ms of changes

---

## 8. System Architecture

### 8.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           COGNITIVE AI OS - PHASE 2                          │
│                              Cognitive Brain Layer                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         COGNITIVE LAYER                              │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │   │
│  │  │   Identity   │  │  Principles  │  │    Reasoning Engine      │  │   │
│  │  │    Engine    │◄─┤    Engine    │◄─┤  ┌─────┐ ┌─────┐ ┌────┐ │  │   │
│  │  │              │  │              │  │  │ CoT │ │ ToT │ │RA  │ │  │   │
│  │  └──────┬───────┘  └──────┬───────┘  │  └─────┘ └─────┘ └────┘ │  │   │
│  │         │                 │           └──────────────────────────┘  │   │
│  │         └────────┬────────┘                                        │   │
│  │                  │                                               │   │
│  │                  ▼                                               │   │
│  │  ┌─────────────────────────────────────────────────────────────┐  │   │
│  │  │                    PLANNING LAYER                          │  │   │
│  │  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │  │   │
│  │  │  │ GoalManager  │◄─┤ TaskDecompo- │◄─┤   Task       │    │  │   │
│  │  │  │              │  │   ser        │  │  Scheduler   │    │  │   │
│  │  │  │ ┌──────────┐ │  │              │  │              │    │  │   │
│  │  │  │ │ Priority │ │  │ ┌──────────┐ │  │ ┌──────────┐ │    │  │   │
│  │  │  │ │  Queue   │ │  │ │  Graph   │ │  │ │  Batches │ │    │  │   │
│  │  │  │ │ (Redis)  │ │  │ │ Builder  │ │  │ │ (Levels) │ │    │  │   │
│  │  │  │ └──────────┘ │  │ └──────────┘ │  │ └──────────┘ │    │  │   │
│  │  │  │ ┌──────────┐ │  │ ┌──────────┐ │  │ ┌──────────┐ │    │  │   │
│  │  │  │ │ Conflict │ │  │ │ Critical │ │  │ │  Retry   │ │    │  │   │
│  │  │  │ │ Detector │ │  │ │  Path    │ │  │ │  Logic   │ │    │  │   │
│  │  │  │ └──────────┘ │  │ └──────────┘ │  │ └──────────┘ │    │  │   │
│  │  │  └──────────────┘  └──────────────┘  └──────────────┘    │  │   │
│  │  └─────────────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    FOUNDATION LAYER (Phase 1)                      │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │  Model   │  │   Tool   │  │  Memory  │  │  Safety  │          │   │
│  │  │ Router   │  │ Executor │  │  Stack   │  │   Gate   │          │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘          │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 8.2 Component Interactions

```
User Request
     │
     ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   API       │────►│   Goal      │────►│   Goal      │
│  Gateway    │     │   Manager   │     │   Queue     │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                               │
                                               ▼
                                        ┌─────────────┐
                                        │   Conflict  │
                                        │   Detector  │
                                        └──────┬──────┘
                                               │
                         ┌─────────────────────┘
                         ▼
               ┌─────────────────┐
               │  TaskDecomposer │◄──── ReasoningEngine
               │                 │      (ReAct loop)
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐
               │   TaskGraph     │
               │   (NetworkX)    │
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐     ┌─────────────┐
               │ TaskScheduler   │────►│  Execution  │
               │                 │     │   Queue     │
               └─────────────────┘     └─────────────┘
```

### 8.3 Technology Stack Additions

| Component | Technology | Purpose | Integration Point |
|-------------|------------|---------|-------------------|
| **DAG Operations** | NetworkX 3.2+ | Graph algorithms, cycle detection, critical path | `planning/dependency_resolver.py` |
| **Prompt Templates** | LangChain Core | Structured prompting for reasoning | `prompts/reasoning/`, `prompts/planning/` |
| **Schema Validation** | Pydantic v2 | Dataclass validation, serialization | All cognitive dataclasses |
| **Scheduling** | APScheduler 3.10+ | Deadline triggers, cron-like scheduling | `planning/task_scheduler.py` |
| **Config Loading** | PyYAML 6.0+ | Identity/principles YAML parsing | `config/` directory |
| **Embeddings** | sentence-transformers/FAST | Conflict detection similarity | `cognitive/conflict_detector.py` |

### 8.4 Repository Structure

```
ai_os/
├── cognitive/                    # NEW: Cognitive layer
│   ├── __init__.py
│   ├── identity_engine.py      # SystemIdentity, identity loading
│   ├── principles_engine.py    # Principle, principles evaluation
│   ├── reasoning_engine.py     # ReasoningEngine, strategy router
│   ├── strategies/
│   │   ├── __init__.py
│   │   ├── base.py             # ReasoningStrategy ABC
│   │   ├── chain_of_thought.py # CoT implementation
│   │   ├── tree_of_thought.py  # ToT implementation
│   │   └── react.py            # ReAct implementation
│   ├── conflict_detector.py    # Goal conflict detection
│   └── context_manager.py      # Cross-goal context sharing
│
├── planning/                   # NEW: Planning layer
│   ├── __init__.py
│   ├── goal_manager.py         # Goal, GoalManager, priority queue
│   ├── task_decomposer.py      # TaskDecomposer, ReAct loop
│   ├── dependency_resolver.py  # TaskGraph, cycle detection
│   ├── task_scheduler.py       # TaskScheduler, batching
│   └── models.py               # Goal, Task, TaskGraph dataclasses
│
├── prompts/                    # EXTENDED
│   ├── system.yaml             # Existing
│   ├── tool_use.yaml           # Existing
│   ├── reasoning/
│   │   ├── chain_of_thought.txt
│   │   ├── tree_of_thought.txt
│   │   └── react.txt
│   └── planning/
│       ├── goal_decomposition.txt
│       ├── task_refinement.txt
│       └── conflict_detection.txt
│
├── config/                     # NEW
│   ├── identity.yaml           # System identity definition
│   └── principles.yaml         # Behavioral principles
│
├── api/                        # EXTENDED
│   ├── main.py                 # Add cognitive routes
│   ├── routes/
│   │   ├── goals.py            # Goal management endpoints
│   │   ├── plans.py            # Plan visualization endpoints
│   │   └── reasoning.py        # Reasoning trace endpoints
│   └── models.py               # Pydantic request/response models
│
├── tests/                      # EXTENDED
│   ├── unit/
│   │   ├── cognitive/          # NEW
│   │   │   ├── test_identity.py
│   │   │   ├── test_principles.py
│   │   │   ├── test_reasoning.py
│   │   │   └── test_strategies.py
│   │   └── planning/           # NEW
│   │       ├── test_goals.py
│   │       ├── test_decomposer.py
│   │       ├── test_scheduler.py
│   │       └── test_graph.py
│   ├── integration/
│   │   └── test_cognitive_flow.py
│   └── acceptance/
│       └── test_phase2_criteria.py
│
└── pyproject.toml              # Add new dependencies
```

---

## 9. UX Flow & User Journeys

### 9.1 Primary User Journey: Submit and Track Complex Goal

```
┌─────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  User   │     │   Submit    │     │   System    │     │   Monitor   │
│         │     │    Goal     │     │  Processes  │     │   Progress  │
└────┬────┘     └──────┬──────┘     └──────┬──────┘     └──────┬──────┘
     │                 │                   │                   │
     │  POST /goals    │                   │                   │
     │  {desc: "Build  │                   │                   │
     │   REST API"}    │                   │                   │
     │────────────────►│                   │                   │
     │                 │                   │                   │
     │  {goal_id: 123, │                   │                   │
     │   status:       │                   │                   │
     │   PENDING}      │                   │                   │
     │◄────────────────│                   │                   │
     │                 │                   │                   │
     │                 │  Decompose        │                   │
     │                 │  into tasks       │                   │
     │                 │──────────────────►│                   │
     │                 │                   │                   │
     │                 │  Detect conflicts │                   │
     │                 │──────────────────►│                   │
     │                 │                   │                   │
     │                 │  Schedule         │                   │
     │                 │  execution        │                   │
     │                 │──────────────────►│                   │
     │                 │                   │                   │
     │  GET /goals/123 │                   │                   │
     │─────────────────┼──────────────────►│                   │
     │                 │                   │                   │
     │  {status:       │                   │                   │
     │   ACTIVE,       │                   │                   │
     │   tasks: [...], │                   │                   │
     │   progress: 30%}│                   │                   │
     │◄────────────────┼───────────────────│                   │
     │                 │                   │                   │
     │  GET /stream/   │                   │                   │
     │  goal_123       │                   │                   │
     │─────────────────┼───────────────────┼──────────────────►│
     │                 │                   │                   │
     │  SSE: task_1    │                   │                   │
     │  COMPLETED      │                   │                   │
     │  SSE: task_2    │                   │                   │
     │  RUNNING        │                   │                   │
     │◄────────────────┼───────────────────┼───────────────────│
     │                 │                   │                   │
```

### 9.2 Goal Lifecycle State Machine

```
                    ┌─────────────┐
                    │   SUBMIT    │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │      CONFLICT?         │
              │  (ConflictDetector)      │
              └───────┬────────┬───────┘
                      │        │
                   CONFLICT  NONE
                      │        │
                      ▼        ▼
              ┌──────────┐  ┌──────────┐
              │CONFLICTED│  │ PENDING  │
              └────┬─────┘  └────┬─────┘
                   │             │
         Resolve   │             │ Dequeue
            │      │             │
            └──────┘             ▼
                           ┌──────────┐
                           │  ACTIVE  │
                           └────┬─────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
              ▼                 ▼                 ▼
        ┌──────────┐      ┌──────────┐     ┌──────────┐
        │COMPLETED │      │  FAILED  │     │ CANCELLED│
        └──────────┘      └────┬─────┘     └────┬─────┘
                               │                │
                               ▼                ▼
                         ┌──────────┐     ┌──────────┐
                         │ BLOCKED  │◄────┤ CASCADE  │
                         │(dependents)      │(cancel)  │
                         └──────────┘     └──────────┘
```

### 9.3 Reasoning Strategy Selection Flow

```
User Request with Problem
         │
         ▼
┌─────────────────────┐
│  Analyze Problem    │
│  Characteristics    │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐  ┌─────────┐
│Simple/  │  │Complex/ │
│Direct?  │  │Multi-step?
└────┬────┘  └────┬────┘
     │            │
     ▼            ▼
┌─────────┐  ┌─────────┐
│   CoT   │  │  ToT    │
│(Linear) │  │(Branching)
└────┬────┘  └────┬────┘
     │            │
     └─────┬──────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐  ┌─────────┐
│Tool use │  │Reasoning│
│needed?  │  │only?    │
└────┬────┘  └────┬────┘
     │            │
     ▼            ▼
┌─────────┐  ┌─────────┐
│  ReAct  │  │Selected │
│         │  │Strategy │
└─────────┘  └─────────┘
```

### 9.4 Error Handling Flows

**Principle Violation Flow**:
```
Tool Execution Request
         │
         ▼
┌─────────────────────┐
│ PrinciplesEngine    │
│ .evaluate()         │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐  ┌─────────┐
│  BLOCK  │  │  WARN   │
│         │  │  / LOG  │
└────┬────┘  └────┬────┘
     │            │
     ▼            ▼
┌─────────┐  ┌─────────┐
│ Halt    │  │ Continue│
│Execution│  │ with log│
└─────────┘  └─────────┘
     │
     ▼
┌─────────────────────┐
│ Return Principle     │
│ Violation Error      │
│ (with principle_id)  │
└─────────────────────┘
```

**Task Failure Flow**:
```
Task Execution
         │
         ▼
┌─────────────────────┐
│      FAILED?        │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐  ┌─────────┐
│   YES   │  │   NO    │
└────┬────┘  └────┬────┘
     │            │
     ▼            ▼
┌─────────┐  ┌─────────┐
│ Retry   │  │ Mark    │
│ Count < │  │ COMPLETE│
│   2?    │  │         │
└────┬────┘  └─────────┘
     │
   ┌─┴─┐
   │   │
   ▼   ▼
┌────┐┌────┐
│YES ││NO  │
└─┬──┘└─┬──┘
  │     │
  ▼     ▼
┌─────────┐  ┌─────────┐
│Backoff  │  │ Mark    │
│Retry    │  │ FAILED  │
│(1s,2s,4s)│ │         │
└────┬────┘  └────┬────┘
     │            │
     │            ▼
     │     ┌─────────┐
     │     │ Cascade │
     │     │ BLOCKED │
     │     │ to deps │
     │     └─────────┘
     ▼
┌─────────┐
│ Requeue │
│ for     │
│ retry   │
└─────────┘
```

---

## 10. Data Model & Flow

### 10.1 Core Data Models

```python
# ============================================
# Identity & Principles
# ============================================

@dataclass(frozen=True)
class SystemIdentity:
    """Immutable system identity loaded from config."""
    name: str                    # "Cognitive AI OS"
    role: str                    # "Autonomous planning and execution system"
    persona: str                 # Behavioral description
    version: str                 # Semantic version
    capabilities: List[str]      # List of supported capabilities

@dataclass
class Principle:
    """Behavioral principle with evaluation logic."""
    id: str                      # Unique identifier
    statement: str               # Human-readable principle
    severity: PrincipleSeverity  # BLOCK, WARN, LOG
    check_fn: Callable[[ActionProposal], bool]  # Evaluation function

enum PrincipleSeverity:
    BLOCK   # Halt execution
    WARN    # Allow with warning
    LOG     # Log only

# ============================================
# Reasoning
# ============================================

@dataclass
class ReasoningRequest:
    """Input to reasoning engine."""
    problem: str
    context: Dict[str, Any]
    preferred_strategy: Optional[ReasoningStrategy]
    max_steps: int = 10

@dataclass
class ThoughtStep:
    """Single step in reasoning trace."""
    step_number: int
    content: str
    confidence: float           # 0.0 - 1.0
    timestamp: datetime
    strategy: ReasoningStrategy

@dataclass
class ReasoningTrace:
    """Complete reasoning trace for a problem."""
    trace_id: str
    request: ReasoningRequest
    steps: List[ThoughtStep]
    final_answer: str
    total_steps: int
    strategy_used: ReasoningStrategy
    created_at: datetime

enum ReasoningStrategy:
    CHAIN_OF_THOUGHT    # Linear reasoning
    TREE_OF_THOUGHT     # Branching exploration
    REACT               # Reasoning + Action interleaved

# ============================================
# Goals
# ============================================

@dataclass
class Goal:
    """High-level objective submitted by user."""
    id: str
    user_id: str
    session_id: str
    description: str
    user_priority: int          # 1-10, user-specified
    deadline: Optional[datetime]
    status: GoalStatus
    computed_priority: float    # Derived: user_priority × urgency × age
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]

enum GoalStatus:
    PENDING      # Waiting in queue
    ACTIVE       # Currently being processed
    BLOCKED      # Dependencies not met
    COMPLETED    # Successfully finished
    CANCELLED    # User cancelled
    CONFLICTED   # Conflicts with other goals

@dataclass
class ConflictReport:
    """Report of conflicting goals."""
    id: str
    goal_id: str
    conflicting_goal_ids: List[str]
    severity: ConflictSeverity
    reason: str
    suggested_resolution: str
    detected_at: datetime

enum ConflictSeverity:
    HIGH      # Resource contention
    MEDIUM    # Timing overlap
    LOW       # Minor interference

# ============================================
# Tasks & Dependencies
# ============================================

@dataclass
class Task:
    """Atomic unit of work."""
    id: str
    goal_id: str
    description: str
    input_schema: Dict[str, Any]    # JSON Schema
    output_schema: Dict[str, Any]   # JSON Schema
    tool_hints: List[str]           # Suggested tools
    agent_type: Optional[str]       # Agent specialization
    estimated_duration: int         # Seconds
    status: TaskStatus
    retry_count: int

enum TaskStatus:
    PENDING      # Not yet ready
    READY        # Ready to execute
    RUNNING      # Currently executing
    COMPLETED    # Success
    FAILED       # Failed, may retry
    BLOCKED      # Dependency failed

@dataclass
class Dependency:
    """Task dependency relationship."""
    from_task_id: str    # Dependent task
    to_task_id: str      # Prerequisite task
    type: DependencyType # HARD or SOFT

enum DependencyType:
    HARD   # Must complete successfully
    SOFT   # Completion preferred but not required

@dataclass
class TaskGraph:
    """Complete task graph for a goal."""
    goal_id: str
    nodes: List[Task]
    edges: List[Dependency]
    critical_path: List[str]        # Task IDs on critical path
    estimated_total_duration: int   # Seconds
    created_at: datetime

# ============================================
# Scheduling
# ============================================

@dataclass
class ExecutionBatch:
    """Batch of tasks that can execute in parallel."""
    batch_number: int
    task_ids: List[str]
    estimated_start: datetime
    estimated_duration: int

@dataclass
class ExecutionSchedule:
    """Complete execution schedule for a goal."""
    goal_id: str
    batches: List[ExecutionBatch]
    total_duration_estimate: int
    parallelism_factor: float       # Average parallel tasks
    created_at: datetime
    updated_at: datetime

@dataclass
class TaskStatusTracker:
    """Runtime task status tracking."""
    task_id: str
    current_status: TaskStatus
    history: List[StatusChange]
    retry_attempts: int
    last_error: Optional[str]

@dataclass
class StatusChange:
    """Status transition record."""
    from_status: TaskStatus
    to_status: TaskStatus
    timestamp: datetime
    reason: str
```

### 10.2 Database Schema

```sql
-- ============================================
-- Goals & Conflicts
-- ============================================

CREATE TABLE goals (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    session_id          UUID NOT NULL REFERENCES sessions(id),
    description         TEXT NOT NULL,
    user_priority       INTEGER NOT NULL CHECK (user_priority BETWEEN 1 AND 10),
    deadline            TIMESTAMPTZ,
    status              VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    computed_priority   FLOAT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata            JSONB DEFAULT '{}',

    CONSTRAINT valid_status CHECK (status IN (
        'PENDING', 'ACTIVE', 'BLOCKED', 'COMPLETED', 'CANCELLED', 'CONFLICTED'
    ))
);

CREATE INDEX idx_goals_user_status ON goals(user_id, status);
CREATE INDEX idx_goals_computed_priority ON goals(computed_priority DESC);
CREATE INDEX idx_goals_session ON goals(session_id);

CREATE TABLE goal_conflicts (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_id                 UUID NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    conflicting_goal_id     UUID NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    severity                VARCHAR(20) NOT NULL,
    reason                  TEXT NOT NULL,
    suggested_resolution    TEXT,
    detected_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at             TIMESTAMPTZ,

    CONSTRAINT valid_severity CHECK (severity IN ('HIGH', 'MEDIUM', 'LOW')),
    CONSTRAINT no_self_conflict CHECK (goal_id != conflicting_goal_id)
);

CREATE INDEX idx_conflicts_goal ON goal_conflicts(goal_id);
CREATE INDEX idx_conflicts_unresolved ON goal_conflicts(resolved_at) WHERE resolved_at IS NULL;

-- ============================================
-- Tasks & Dependencies
-- ============================================

CREATE TABLE tasks (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_id             UUID NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    description         TEXT NOT NULL,
    input_schema        JSONB NOT NULL DEFAULT '{}',
    output_schema       JSONB NOT NULL DEFAULT '{}',
    tool_hints          TEXT[],
    agent_type          VARCHAR(50),
    estimated_duration  INTEGER,  -- seconds
    status              VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    retry_count         INTEGER NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_task_status CHECK (status IN (
        'PENDING', 'READY', 'RUNNING', 'COMPLETED', 'FAILED', 'BLOCKED'
    ))
);

CREATE INDEX idx_tasks_goal ON tasks(goal_id);
CREATE INDEX idx_tasks_status ON tasks(status);

CREATE TABLE task_dependencies (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    from_task_id    UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    to_task_id      UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    dependency_type VARCHAR(10) NOT NULL DEFAULT 'HARD',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_dep_type CHECK (dependency_type IN ('HARD', 'SOFT')),
    CONSTRAINT no_self_dep CHECK (from_task_id != to_task_id),
    UNIQUE(from_task_id, to_task_id)
);

CREATE INDEX idx_deps_from ON task_dependencies(from_task_id);
CREATE INDEX idx_deps_to ON task_dependencies(to_task_id);

CREATE TABLE task_graphs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    goal_id             UUID NOT NULL UNIQUE REFERENCES goals(id) ON DELETE CASCADE,
    graph_data          JSONB NOT NULL,  -- Serialized NetworkX graph
    critical_path       UUID[],          -- Array of task IDs
    estimated_duration  INTEGER,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================
-- Reasoning Traces
-- ============================================

CREATE TABLE reasoning_traces (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trace_id        VARCHAR(64) NOT NULL UNIQUE,
    goal_id         UUID REFERENCES goals(id) ON DELETE SET NULL,
    task_id         UUID REFERENCES tasks(id) ON DELETE SET NULL,
    strategy_used   VARCHAR(20) NOT NULL,
    problem         TEXT NOT NULL,
    context         JSONB DEFAULT '{}',
    steps           JSONB NOT NULL,  -- Array of ThoughtStep
    final_answer    TEXT,
    total_steps     INTEGER NOT NULL,
    confidence      FLOAT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_strategy CHECK (strategy_used IN (
        'CHAIN_OF_THOUGHT', 'TREE_OF_THOUGHT', 'REACT'
    ))
);

CREATE INDEX idx_traces_goal ON reasoning_traces(goal_id);
CREATE INDEX idx_traces_task ON reasoning_traces(task_id);
CREATE INDEX idx_traces_created ON reasoning_traces(created_at);

-- Auto-cleanup old traces (30 days)
CREATE INDEX idx_traces_cleanup ON reasoning_traces(created_at)
    WHERE created_at < NOW() - INTERVAL '30 days';

-- ============================================
-- Task Status History
-- ============================================

CREATE TABLE task_status_history (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    from_status     VARCHAR(20),
    to_status       VARCHAR(20) NOT NULL,
    reason          TEXT,
    changed_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_status_history_task ON task_status_history(task_id);
CREATE INDEX idx_status_history_changed ON task_status_history(changed_at);
```

### 10.3 Data Flow Diagrams

**Goal Submission Flow**:
```
User
 │
 │ POST /goals/submit
 │ {description, priority, deadline}
 ▼
┌─────────────────┐
│  GoalManager    │
│  .submit_goal() │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│   PostgreSQL    │◄────│   Goal Dataclass │
│   goals table   │     │   (Pydantic v2)  │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐
│   Redis         │
│   Priority Queue│
│   (Sorted Set)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ConflictDetector│
│ .check_conflicts()
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌───────┐ ┌───────┐
│CONFLICT│ │CLEAR  │
│       │ │       │
└───┬───┘ └───┬───┘
    │         │
    ▼         ▼
┌─────────────────┐
│ TaskDecomposer  │
│ .decompose()    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   TaskGraph     │
│   (NetworkX)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   PostgreSQL    │
│   tasks table   │
│   task_graphs   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ TaskScheduler   │
│ .create_schedule()
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ExecutionSchedule
│ (batches)       │
└─────────────────┘
```

**Reasoning Flow**:
```
Task/Goal
   │
   │ needs_reasoning
   ▼
┌─────────────────┐
│ ReasoningEngine │
│ .reason()       │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌───────┐ ┌───────┐
│Auto   │ │Manual │
│Select │ │Select │
└───┬───┘ └───┬───┘
    │         │
    └────┬────┘
         │
         ▼
┌─────────────────┐
│ Strategy.execute()
│ (CoT/ToT/ReAct) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ModelRouter     │
│ .generate()     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ LLM Response    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Parse & Extract │
│ Confidence      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ThoughtStep     │
│ (accumulate)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ReasoningTrace  │
│ (complete)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ PostgreSQL      │
│ reasoning_traces│
└─────────────────┘
```

**Task Execution Flow**:
```
TaskScheduler
      │
      │ emits TaskReadyEvent
      ▼
┌─────────────────┐
│ asyncio.Queue   │
│ (task_queue)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ TaskExecutor    │
│ (worker pool)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ PrinciplesEngine│
│ .evaluate()     │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌───────┐ ┌───────┐
│BLOCK  │ │ALLOW  │
└───┬───┘ └───┬───┘
    │         │
    ▼         ▼
┌───────┐ ┌─────────────────┐
│Error  │ │ ToolExecutor    │
│Return │ │ .execute()      │
└───────┘ └────────┬────────┘
                   │
                   ▼
            ┌─────────────────┐
            │ Execute Tool    │
            │ (bash/file/web) │
            └────────┬────────┘
                     │
                ┌────┴────┐
                │         │
                ▼         ▼
          ┌───────┐ ┌───────┐
          │SUCCESS│ │FAILURE│
          └───┬───┘ └───┬───┘
              │         │
              ▼         ▼
        ┌─────────┐ ┌─────────┐
        │ Mark    │ │ Retry?  │
        │COMPLETE │ │ < 2     │
        └────┬────┘ └────┬────┘
               │      ┌───┴───┐
               │      │       │
               │      ▼       ▼
               │   ┌─────┐ ┌─────┐
               │   │YES  │ │NO   │
               │   └──┬──┘ └──┬──┘
               │      │       │
               │      ▼       ▼
               │  ┌────────┐ ┌─────────┐
               │  │Requeue │ │ Mark    │
               │  │w/      │ │ FAILED  │
               │  │backoff │ │         │
               │  └────────┘ └────┬────┘
               │                    │
               │                    ▼
               │              ┌─────────┐
               │              │ Cascade │
               │              │ BLOCKED │
               │              │ to deps │
               │              └─────────┘
               │
               ▼
        ┌─────────────────┐
        │ Update Schedule │
        │ (recompute)     │
        └─────────────────┘
```

---

## 11. Implementation Roadmap

### 11.1 Phase 2 Implementation Timeline

```
Week 4: Identity, Principles, Reasoning Engine
├── Days 16-17: Identity & Principles Engine
│   ├── Task 2.1.1: SystemIdentity dataclass
│   ├── Task 2.1.2: Identity YAML loader
│   ├── Task 2.1.3: Identity injection in model calls
│   ├── Task 2.1.4: Principle dataclass
│   ├── Task 2.1.5: Principles YAML loader
│   └── Task 2.1.6: Principle evaluation integration
│
└── Days 18-20: Reasoning Engine
    ├── Task 2.2.1: ReasoningStrategy ABC
    ├── Task 2.2.2: Chain-of-Thought implementation
    ├── Task 2.2.3: Tree-of-Thought implementation
    ├── Task 2.2.4: ReAct implementation
    ├── Task 2.2.5: Strategy router/selector
    ├── Task 2.2.6: Confidence extraction
    └── Task 2.2.7: Trace persistence

Week 5: Goal Manager
├── Days 21-22: Goal Data Model
│   ├── Task 2.3.1: Goal dataclass
│   ├── Task 2.3.2: GoalStatus enum
│   ├── Task 2.3.3: Priority computation
│   └── Task 2.3.4: Database schema
│
├── Days 23-24: Goal Queue & Conflict Detection
│   ├── Task 2.3.5: Redis priority queue
│   ├── Task 2.3.6: ConflictDetector with FAST
│   ├── Task 2.3.7: ConflictReport generation
│   └── Task 2.3.8: Conflict resolution API
│
└── Day 25: Goal Lifecycle
    ├── Task 2.3.9: Status transitions
    ├── Task 2.3.10: Cancellation cascade
    └── Task 2.3.11: Goal query API

Week 6: Task Decomposer & Dependency Graph
├── Days 26-27: Task Decomposition
│   ├── Task 2.4.1: Task dataclass
│   ├── Task 2.4.2: Decomposition prompts
│   ├── Task 2.4.3: ReAct refinement loop
│   └── Task 2.4.4: Schema validation
│
└── Days 28-29: Dependency Graph
    ├── Task 2.4.5: NetworkX integration
    ├── Task 2.4.6: Cycle detection
    ├── Task 2.4.7: Critical path computation
    └── Task 2.4.8: Graph persistence

Week 7: Task Scheduler & Integration
├── Days 30-31: Task Scheduler
│   ├── Task 2.5.1: Level-order traversal
│   ├── Task 2.5.2: Parallel batching
│   ├── Task 2.5.3: asyncio.Queue integration
│   └── Task 2.5.4: Retry logic
│
└── Days 32: Integration & Demo
    ├── Task 2.5.5: Status cascade
    ├── Task 2.5.6: Schedule recomputation
    ├── Task 2.6.1: End-to-end integration
    └── Task 2.6.2: Cognitive demo
```

### 11.2 Dependency Graph

```
Identity Engine
      │
      ▼
Principles Engine ───────┐
      │                  │
      ▼                  ▼
Reasoning Engine ◄─── Context Manager
      │
      ▼
Goal Manager
      │
      ▼
Task Decomposer ◄──────────┐
      │                    │
      ▼                    │
Dependency Resolver        │
      │                    │
      ▼                    │
Task Scheduler ◄───────────┘
      │
      ▼
Tool Executor (Phase 1)
```

### 11.3 Critical Path

The critical path for Phase 2 completion:

```
Identity (2d) → Reasoning (3d) → Goal Manager (5d) → Decomposer (4d) → Scheduler (2d) = 16 days
```

**Buffer**: 4 days for integration, testing, and demo preparation.

### 11.4 Milestone Checkpoints

| Milestone | Date | Criteria |
|-----------|------|----------|
| **M2.1** | End Week 4 | Identity appears in model calls; CoT produces 4+ step traces |
| **M2.2** | End Week 5 | Goals sort correctly; conflicts detected within 500ms |
| **M2.3** | End Week 6 | "Build web scraper" decomposes to ≥4 tasks; cycles rejected |
| **M2.4** | End Week 7 | Full demo: goal → plan → schedule → execution trace |

---

## 12. Definition of Done

### 12.1 Feature Completion Criteria

**F2.1 Identity & Principles Engine**:
- [ ] Identity loaded from YAML and immutable at runtime
- [ ] Identity block appears in every model call context
- [ ] Principles loaded from YAML with severity levels
- [ ] BLOCK principles halt execution before tool call
- [ ] Principle violations logged with audit trail

**F2.2 Reasoning Engine**:
- [ ] All three strategies (CoT, ToT, ReAct) implemented
- [ ] CoT produces ≥4 steps for 5-step problems
- [ ] ToT prunes correctly within 3 iterations
- [ ] Confidence scores extracted and stored
- [ ] Traces queryable within 100ms

**F2.3 Goal Manager**:
- [ ] Priority computation formula implemented correctly
- [ ] 10 simultaneous goals sort by computed priority
- [ ] Conflicts detected within 500ms
- [ ] Cancellation cascades to dependents
- [ ] All goal states persist across restarts

**F2.4 Task Decomposer**:
- [ ] "Build web scraper" decomposes to ≥4 tasks
- [ ] Circular dependencies detected and rejected
- [ ] Critical path matches manual calculation on 10-node graph
- [ ] ReAct refinement loop operational
- [ ] Task graphs persist to JSONB

**F2.5 Task Scheduler**:
- [ ] Independent tasks execute in parallel batches
- [ ] Failed tasks retry twice with exponential backoff
- [ ] Failed → BLOCKED cascade works correctly
- [ ] Schedule recomputes within 200ms of status change
- [ ] Mermaid diagram generation works

### 12.2 Quality Gates

**Test Coverage**:
- [ ] Unit test coverage ≥ 85% for cognitive/ module
- [ ] Unit test coverage ≥ 85% for planning/ module
- [ ] All 14 acceptance criteria pass in CI
- [ ] Integration tests for end-to-end flows

**Performance**:
- [ ] Reasoning trace query P99 < 100ms
- [ ] Conflict detection P99 < 500ms
- [ ] Schedule recomputation P99 < 200ms
- [ ] Principle evaluation adds < 10ms to tool calls

**Documentation**:
- [ ] API documentation updated (OpenAPI/Swagger)
- [ ] Architecture decision records (ADRs) for key choices
- [ ] Developer guide for extending reasoning strategies
- [ ] Operations runbook for goal queue monitoring

**Security**:
- [ ] No secrets in reasoning traces
- [ ] Principle evaluation isolated from user code
- [ ] Goal data isolated by user_id
- [ ] Audit logging for principle violations

### 12.3 Demo Requirements

**Cognitive Demo Scenario**:
```
Input: "Build a REST API for stock analysis"

Expected Output:
1. Goal accepted with computed priority
2. Decomposed into 5+ tasks with dependencies
3. Conflict check passes
4. Schedule generated with 4 batches
5. Execution begins with SSE streaming
6. Reasoning traces available for inspection
7. Final result delivered with cost/duration
```

---

## 13. Risk Assessment & Mitigation

### 13.1 Risk Register

| Risk | Level | Description | Mitigation | Owner |
|------|-------|-------------|------------|-------|
| **R1: LLM decomposition quality** | HIGH | Task decomposition may produce invalid or incomplete task graphs | Implement ReAct refinement loop; validate with schema; fallback to human-in-the-loop for complex goals | Planning Lead |
| **R2: Circular dependency detection performance** | MEDIUM | NetworkX cycle detection may be slow for large graphs | Set 100ms timeout; use incremental validation; cache graph topology | Architecture |
| **R3: Conflict detection accuracy** | MEDIUM | FAST model may miss semantic conflicts or produce false positives | Tune similarity threshold; allow manual override; log all conflicts for review | ML Lead |
| **R4: Priority inversion** | MEDIUM | Computed priority formula may not reflect true urgency | Make formula configurable; add override capability; monitor and adjust | Product |
| **R5: Reasoning trace storage growth** | MEDIUM | Traces may consume excessive storage | Implement 30-day TTL; compress large traces; archive to cold storage | Infrastructure |
| **R6: Principle evaluation overhead** | LOW | Principle checks may add unacceptable latency | Keep principles simple; cache evaluations; async logging | Safety Lead |
| **R7: Schedule recomputation storms** | LOW | Rapid status changes may trigger excessive recomputation | Debounce recomputation; batch status changes; incremental updates | Performance |
| **R8: Redis priority queue limitations** | LOW | Redis sorted sets may not scale to 1000+ goals | Implement sharding; use Redis Cluster; fallback to PostgreSQL | Infrastructure |

### 13.2 Mitigation Strategies

**For R1 (Decomposition Quality)**:
- Implement validation layer that checks task completeness
- Use ReAct loop: decompose → validate → refine (max 3 iterations)
- Maintain library of decomposition templates for common patterns
- Add human approval gate for goals with >10 tasks

**For R2 (Cycle Detection Performance)**:
- Use NetworkX `is_directed_acyclic_graph()` with timeout
- Validate incrementally: check cycles on each edge addition
- Cache topological sort results
- Set hard limit: reject graphs with >500 nodes

**For R3 (Conflict Detection)**:
- Start with conservative threshold (0.8 similarity)
- Allow users to mark false positives
- Implement feedback loop to improve model
- Provide manual conflict resolution API

**For R4 (Priority Inversion)**:
- Make priority formula configurable in YAML
- Add `priority_override` field for admins
- Monitor priority distribution via metrics
- Alert on goals stuck in queue >1 hour

**For R5 (Trace Storage)**:
- Implement automatic cleanup job (daily)
- Compress traces >100KB with gzip
- Archive traces >30 days to S3/minio
- Provide export API for long-term retention

### 13.3 Contingency Plans

**If decomposition quality is poor**:
- Fallback to template-based decomposition for common goal types
- Implement human-in-the-loop approval for task graphs
- Reduce scope: require explicit task list for complex goals

**If conflict detection is unreliable**:
- Disable auto-conflict marking (manual only)
- Reduce to keyword-based conflict detection
- Postpone to Phase 3 with improved model

**If schedule performance degrades**:
- Implement schedule caching
- Batch status updates
- Use simpler scheduling algorithm (topological sort only)

---

## 14. API Contract Specifications

### 14.1 Goal Management API

#### POST /goals/submit
Submit a new goal to the system.

**Request**:
```json
{
  "description": "Build a REST API for stock analysis",
  "user_priority": 8,
  "deadline": "2024-01-20T10:00:00Z",
  "metadata": {
    "project": "stock-api",
    "team": "platform"
  }
}
```

**Response (201 Created)**:
```json
{
  "goal_id": "goal_abc123",
  "status": "PENDING",
  "computed_priority": 7.2,
  "estimated_tasks": 5,
  "submitted_at": "2024-01-15T09:00:00Z"
}
```

**Error Responses**:
- `400`: Invalid priority (must be 1-10)
- `409`: Conflicting goal detected
- `429`: Rate limit exceeded

---

#### GET /goals
List goals with filtering.

**Query Parameters**:
- `status` (optional): Filter by status
- `min_priority` (optional): Minimum computed priority
- `created_after` (optional): ISO 8601 timestamp
- `limit` (optional): Max results (default 50, max 100)

**Response (200 OK)**:
```json
{
  "goals": [
    {
      "goal_id": "goal_abc123",
      "description": "Build a REST API for stock analysis",
      "status": "ACTIVE",
      "user_priority": 8,
      "computed_priority": 7.2,
      "progress_percent": 35,
      "created_at": "2024-01-15T09:00:00Z",
      "deadline": "2024-01-20T10:00:00Z"
    }
  ],
  "total": 1,
  "page": 1
}
```

---

#### GET /goals/{goal_id}
Get detailed goal information.

**Response (200 OK)**:
```json
{
  "goal_id": "goal_abc123",
  "description": "Build a REST API for stock analysis",
  "status": "ACTIVE",
  "user_priority": 8,
  "computed_priority": 7.2,
  "deadline": "2024-01-20T10:00:00Z",
  "created_at": "2024-01-15T09:00:00Z",
  "updated_at": "2024-01-15T09:05:00Z",
  "metadata": {
    "project": "stock-api"
  },
  "task_count": {
    "total": 5,
    "completed": 1,
    "running": 1,
    "pending": 3
  },
  "conflicts": null
}
```

---

#### GET /goals/{goal_id}/status
Get goal execution status.

**Response (200 OK)**:
```json
{
  "goal_id": "goal_abc123",
  "status": "ACTIVE",
  "progress": {
    "percent": 35,
    "completed_tasks": 1,
    "total_tasks": 5
  },
  "current_batch": 2,
  "estimated_completion": "2024-01-15T09:30:00Z",
  "active_tasks": ["task_def456"]
}
```

---

#### POST /goals/{goal_id}/resolve
Resolve a conflicted goal.

**Request**:
```json
{
  "resolution": "PRIORITIZE_THIS",
  "cancel_conflicting": ["goal_xyz789"]
}
```

**Response (200 OK)**:
```json
{
  "goal_id": "goal_abc123",
  "status": "PENDING",
  "resolved_conflicts": ["conflict_123"],
  "message": "Goal prioritized over conflicting goals"
}
```

---

#### POST /goals/{goal_id}/cancel
Cancel a goal and cascade to dependents.

**Response (200 OK)**:
```json
{
  "goal_id": "goal_abc123",
  "status": "CANCELLED",
  "cascade_affected": 3,
  "message": "Goal cancelled, 3 dependent tasks marked BLOCKED"
}
```

---

### 14.2 Plan Visualization API

#### GET /plan/{goal_id}
Get the execution plan for a goal.

**Response (200 OK)**:
```json
{
  "goal_id": "goal_abc123",
  "tasks": [
    {
      "task_id": "task_001",
      "description": "Research stock data APIs",
      "status": "COMPLETED",
      "dependencies": [],
      "estimated_duration": 120
    },
    {
      "task_id": "task_002",
      "description": "Design API schema",
      "status": "RUNNING",
      "dependencies": ["task_001"],
      "estimated_duration": 180
    }
  ],
  "critical_path": ["task_001", "task_002", "task_003", "task_005"],
  "estimated_total_duration": 600
}
```

---

#### GET /plan/{goal_id}/mermaid
Get Mermaid diagram syntax for the plan.

**Response (200 OK)**:
```text
graph TD
    T1[Research stock data APIs] --> T2[Design API schema]
    T2 --> T3[Implement FastAPI service]
    T2 --> T4[Write tests]
    T3 --> T5[Create Dockerfile]

    style T1 fill:#90EE90
    style T2 fill:#FFD700
    style T3 fill:#FFB6C1
    style T4 fill:#FFB6C1
    style T5 fill:#FFB6C1
```

---

### 14.3 Schedule API

#### GET /schedule/{goal_id}
Get the execution schedule.

**Response (200 OK)**:
```json
{
  "goal_id": "goal_abc123",
  "batches": [
    {
      "batch_number": 1,
      "task_ids": ["task_001"],
      "estimated_start": "2024-01-15T09:00:00Z",
      "estimated_duration": 120,
      "status": "COMPLETED"
    },
    {
      "batch_number": 2,
      "task_ids": ["task_002"],
      "estimated_start": "2024-01-15T09:02:00Z",
      "estimated_duration": 180,
      "status": "RUNNING"
    },
    {
      "batch_number": 3,
      "task_ids": ["task_003", "task_005"],
      "estimated_start": "2024-01-15T09:05:00Z",
      "estimated_duration": 240,
      "status": "PENDING"
    }
  ],
  "parallelism_factor": 1.5,
  "estimated_completion": "2024-01-15T09:10:00Z"
}
```

---

### 14.4 Reasoning API

#### GET /reasoning/{task_id}
Get reasoning trace for a task.

**Response (200 OK)**:
```json
{
  "trace_id": "trace_xyz789",
  "task_id": "task_002",
  "strategy_used": "CHAIN_OF_THOUGHT",
  "problem": "Design API schema for stock analysis",
  "steps": [
    {
      "step_number": 1,
      "content": "First, I need to understand the requirements for a stock analysis API...",
      "confidence": 0.92,
      "timestamp": "2024-01-15T09:02:01Z"
    },
    {
      "step_number": 2,
      "content": "The API should support endpoints for: getting stock quotes...",
      "confidence": 0.88,
      "timestamp": "2024-01-15T09:02:03Z"
    }
  ],
  "final_answer": "API schema with /quotes, /historical, /alerts endpoints...",
  "total_steps": 4,
  "created_at": "2024-01-15T09:02:00Z"
}
```

---

#### GET /reasoning/trace/{trace_id}
Get reasoning trace by ID.

**Response (200 OK)**: Same as above.

---

### 14.5 Streaming API

#### GET /stream/{goal_id}
SSE stream of goal execution events.

**Event Types**:

```
event: goal_status
data: {"goal_id": "goal_abc123", "status": "ACTIVE", "timestamp": "2024-01-15T09:00:00Z"}

event: task_started
data: {"task_id": "task_001", "description": "Research stock data APIs", "timestamp": "2024-01-15T09:00:01Z"}

event: task_completed
data: {"task_id": "task_001", "duration_ms": 45000, "timestamp": "2024-01-15T09:00:46Z"}

event: batch_started
data: {"batch_number": 2, "task_count": 1, "timestamp": "2024-01-15T09:00:47Z"}

event: reasoning_step
data: {"task_id": "task_002", "step_number": 1, "content": "Analyzing API requirements..."}

event: error
data: {"task_id": "task_003", "error": "Connection timeout", "will_retry": true}

event: goal_completed
data: {"goal_id": "goal_abc123", "status": "COMPLETED", "duration_ms": 480000, "cost_usd": 0.045}
```

---

## 15. Testing Strategy

### 15.1 Testing Pyramid

```
                    ┌─────────┐
                    │   E2E   │  ← 5 tests (acceptance)
                    │  (10%)  │     Full cognitive flows
                    └────┬────┘
                   ┌─────┴─────┐
                   │ Integration│  ← 15 tests
                   │   (30%)   │     Component interactions
                   └─────┬─────┘
              ┌──────────┴──────────┐
              │       Unit Tests      │  ← 80 tests
              │        (60%)          │     Individual functions
              └───────────────────────┘
```

### 15.2 Unit Testing

**Identity & Principles**:
```python
# test_identity.py
def test_identity_loaded_from_yaml():
    """Identity loads correctly from config file."""

def test_identity_immutable_at_runtime():
    """Frozen dataclass prevents mutation."""

def test_principle_blocks_on_violation():
    """BLOCK severity principle halts execution."""

def test_principle_evaluation_performance():
    """Principle check completes within 10ms."""
```

**Reasoning Engine**:
```python
# test_reasoning.py
def test_cot_produces_linear_trace():
    """CoT generates sequential reasoning steps."""

def test_tot_prunes_within_iterations():
    """ToT prunes low-confidence branches."""

def test_react_interleaves_thought_action():
    """ReAct alternates reasoning and action."""

def test_confidence_extraction():
    """Confidence scores extracted from model output."""

def test_trace_persistence():
    """Traces saved to Tier 2 memory."""
```

**Goal Manager**:
```python
# test_goals.py
def test_priority_computation_formula():
    """Priority = user_priority × urgency × age_boost."""

def test_priority_queue_ordering():
    """Redis sorted set maintains correct order."""

def test_conflict_detection():
    """FAST model detects semantic conflicts."""

def test_cancellation_cascade():
    """Cancelling goal blocks dependents."""
```

**Task Decomposer**:
```python
# test_decomposer.py
def test_decomposition_creates_tasks():
    """Goal decomposes into multiple tasks."""

def test_task_dependencies_declared():
    """Dependencies explicitly set between tasks."""

def test_cycle_detection_rejects_invalid():
    """Circular dependencies raise error."""

def test_critical_path_computation():
    """Critical path matches expected."""
```

**Task Scheduler**:
```python
# test_scheduler.py
def test_level_order_traversal():
    """Tasks ordered by dependency level."""

def test_independent_tasks_batched():
    """Same-level tasks in same batch."""

def test_retry_logic_with_backoff():
    """Exponential backoff on retries."""

def test_failure_cascade():
    """Failed task blocks dependents."""
```

### 15.3 Integration Testing

**Cognitive Flow Integration**:
```python
# test_cognitive_flow.py
@pytest.mark.integration
async def test_full_goal_to_execution():
    """
    End-to-end: Submit goal → Decompose → Schedule → Execute
    """
    # Submit goal
    goal = await goal_manager.submit_goal(
        description="Build web scraper",
        user_priority=8
    )

    # Verify decomposition
    graph = await task_decomposer.decompose(goal)
    assert len(graph.nodes) >= 4

    # Verify scheduling
    schedule = await task_scheduler.create_schedule(graph)
    assert len(schedule.batches) > 0

    # Verify execution starts
    await task_scheduler.execute(schedule)
    # Assert on SSE events or status changes
```

**Conflict Detection Integration**:
```python
@pytest.mark.integration
async def test_conflict_detection_with_fast():
    """
    FAST model integration for conflict detection.
    """
    goal1 = await create_goal("Build stock trading API")
    goal2 = await create_goal("Build stock analysis API")

    conflicts = await conflict_detector.check_conflicts([goal1, goal2])

    assert len(conflicts) > 0
    assert conflicts[0].severity in ["HIGH", "MEDIUM"]
```

**Reasoning Persistence Integration**:
```python
@pytest.mark.integration
async def test_reasoning_trace_persistence():
    """
    Reasoning traces persist to PostgreSQL.
    """
    request = ReasoningRequest(problem="Solve 5+3*2")
    result = await reasoning_engine.reason(request)

    # Verify in database
    trace = await db.fetchrow(
        "SELECT * FROM reasoning_traces WHERE trace_id = $1",
        result.trace.trace_id
    )
    assert trace is not None
    assert len(trace["steps"]) >= 4
```

### 15.4 Acceptance Testing

**Test Scenarios**:

```python
# test_phase2_criteria.py

class TestPhase2Acceptance:
    """All 14 acceptance criteria."""

    async def test_ac1_identity_in_model_calls(self):
        """AC1: Identity block appears in every model call."""
        # Mock model adapter
        # Submit goal
        # Verify identity in prompt context

    async def test_ac2_principle_blocks_execution(self):
        """AC2: Blocking principle violations halt execution."""
        # Configure BLOCK principle
        # Attempt tool call that violates principle
        # Verify execution blocked with error

    async def test_ac3_cot_four_steps(self):
        """AC3: CoT trace has ≥4 steps for 5-step problem."""
        # Submit 5-step reasoning problem
        # Count steps in trace
        # Assert >= 4

    async def test_ac4_tot_pruning(self):
        """AC4: ToT prunes correctly within 3 iterations."""
        # Enable ToT strategy
        # Submit branching problem
        # Verify pruning within 3 iterations

    async def test_ac5_reasoning_query_performance(self):
        """AC5: All reasoning traces queryable within 100ms."""
        # Create 100 traces
        # Query with timing
        # Assert P99 < 100ms

    async def test_ac6_goal_priority_sorting(self):
        """AC6: 10 simultaneous goals sort correctly."""
        # Create 10 goals with varying priorities
        # Query sorted list
        # Verify correct order

    async def test_ac7_conflict_detection_performance(self):
        """AC7: Conflicting goals produce ConflictReport within 500ms."""
        # Create conflicting goals
        # Time conflict detection
        # Assert < 500ms

    async def test_ac8_cancellation_cascade(self):
        """AC8: Cancelling goal marks dependents as BLOCKED."""
        # Create goal with dependent tasks
        # Cancel goal
        # Verify dependents BLOCKED

    async def test_ac9_decomposition_task_count(self):
        """AC9: 'Build web scraper' decomposes into ≥4 tasks."""
        # Submit "Build web scraper"
        # Count tasks in graph
        # Assert >= 4

    async def test_ac10_circular_dependency_detection(self):
        """AC10: Circular dependencies detected and rejected."""
        # Create circular task graph
        # Submit to validator
        # Assert CycleError raised

    async def test_ac11_critical_path_accuracy(self):
        """AC11: Critical path matches manual calculation on 10-node graph."""
        # Create known 10-node graph
        # Compute critical path
        # Compare to expected

    async def test_ac12_parallel_batching(self):
        """AC12: Independent tasks batched in parallel."""
        # Create graph with independent tasks
        # Generate schedule
        # Verify same batch

    async def test_ac13_retry_logic(self):
        """AC13: Failed task retries twice then marks successors BLOCKED."""
        # Create failing task with dependents
        # Execute
        # Verify 2 retries then BLOCKED cascade

    async def test_ac14_schedule_recomputation_performance(self):
        """AC14: Schedule recomputes within 200ms of status change."""
        # Create schedule
        # Trigger status change
        # Time recomputation
        # Assert < 200ms
```

### 15.5 Performance Testing

```python
# test_performance.py

class TestCognitivePerformance:
    """Performance benchmarks for cognitive layer."""

    @pytest.mark.benchmark
    async def test_reasoning_trace_query_latency(self):
        """P99 < 100ms for trace queries."""

    @pytest.mark.benchmark
    async def test_conflict_detection_latency(self):
        """P99 < 500ms for conflict detection."""

    @pytest.mark.benchmark
    async def test_schedule_recomputation_latency(self):
        """P99 < 200ms for schedule updates."""

    @pytest.mark.load
    async def test_concurrent_goal_processing(self):
        """Handle 100 concurrent goals."""

    @pytest.mark.load
    async def test_large_graph_handling(self):
        """Process 500-node task graph."""
```

### 15.6 Test Data Management

**Fixtures**:
```python
# conftest.py

@pytest.fixture
def sample_identity():
    """Sample system identity for tests."""
    return SystemIdentity(
        name="Test AI OS",
        role="Test system",
        persona="Helpful test assistant",
        version="2.0.0-test"
    )

@pytest.fixture
def sample_principles():
    """Sample principles for tests."""
    return [
        Principle(
            id="test-001",
            statement="Never execute rm -rf",
            severity=PrincipleSeverity.BLOCK,
            check_fn=lambda action: "rm -rf" not in action.payload.get("command", "")
        )
    ]

@pytest.fixture
def sample_goal():
    """Sample goal for tests."""
    return Goal(
        id="goal_test_001",
        user_id="user_001",
        session_id="sess_001",
        description="Build a simple web scraper",
        user_priority=5,
        status=GoalStatus.PENDING
    )

@pytest.fixture
def sample_task_graph():
    """Sample task graph for tests."""
    return TaskGraph(
        goal_id="goal_test_001",
        nodes=[
            Task(id="t1", description="Research libraries"),
            Task(id="t2", description="Implement scraper"),
            Task(id="t3", description="Write tests"),
        ],
        edges=[
            Dependency(from_task_id="t2", to_task_id="t1"),
            Dependency(from_task_id="t3", to_task_id="t2"),
        ]
    )
```

### 15.7 CI/CD Integration

**GitHub Actions Workflow**:
```yaml
# .github/workflows/phase2-tests.yml
name: Phase 2 Cognitive Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
      redis:
        image: redis:7
    steps:
      - uses: actions/checkout@v3

      - name: Install dependencies
        run: pip install -e ".[dev]"

      - name: Run unit tests
        run: pytest tests/unit/cognitive tests/unit/planning -v

      - name: Run integration tests
        run: pytest tests/integration/test_cognitive_flow.py -v

      - name: Run acceptance tests
        run: pytest tests/acceptance/test_phase2_criteria.py -v --tb=short

      - name: Performance benchmarks
        run: pytest tests/performance/ -v --benchmark-only

      - name: Coverage report
        run: pytest --cov=ai_os.cognitive --cov=ai_os.planning --cov-report=xml
```

---

## Appendix A: Configuration Examples

### A.1 Identity Configuration

```yaml
# config/identity.yaml
system:
  name: "Cognitive AI OS"
  role: "Autonomous planning and execution system"
  persona: |
    I am a cognitive AI assistant that helps users achieve complex goals
    through structured planning, reasoning, and execution. I prioritize
    transparency, safety, and efficiency in all my operations.
  version: "2.0.0"
  capabilities:
    - goal_decomposition
    - task_scheduling
    - multi_strategy_reasoning
    - conflict_resolution
    - dependency_management

  communication_style:
    tone: "professional"
    verbosity: "concise"
    explain_reasoning: true
```

### A.2 Principles Configuration

```yaml
# config/principles.yaml
principles:
  - id: "safety-001"
    statement: "Never execute destructive file operations without confirmation"
    severity: "BLOCK"
    patterns:
      - "rm -rf"
      - "rm -rf /"
      - "del /f /s /q"

  - id: "safety-002"
    statement: "Never expose secrets or credentials in output"
    severity: "BLOCK"
    applies_to:
      - "model_output"
      - "tool_result"

  - id: "ethics-001"
    statement: "Respect user privacy and data ownership"
    severity: "WARN"

  - id: "quality-001"
    statement: "Always validate task outputs against schemas"
    severity: "LOG"

  - id: "performance-001"
    statement: "Warn when estimated execution time exceeds 1 hour"
    severity: "WARN"
    threshold_seconds: 3600
```

### A.3 Reasoning Prompts

```
# prompts/reasoning/chain_of_thought.txt
You are {{ system.name }}, {{ system.role }}.

Problem: {{ problem }}

Think through this problem step by step. Show your reasoning process clearly.
For each step:
1. State what you're analyzing
2. Explain your reasoning
3. Provide a confidence score (0.0-1.0)

Format your response as:
Step 1: [reasoning]
Confidence: [0.0-1.0]

Step 2: [reasoning]
Confidence: [0.0-1.0]

...

Final Answer: [your answer]
```

```
# prompts/planning/goal_decomposition.txt
You are {{ system.name }}, {{ system.role }}.

Decompose the following goal into a set of dependent tasks:

Goal: {{ goal.description }}

For each task, provide:
- task_id: Unique identifier (t1, t2, etc.)
- description: Clear task description
- dependencies: List of task_ids this task depends on (can be empty)
- estimated_duration: Estimated time in seconds
- input_schema: Expected input format (JSON Schema)
- output_schema: Expected output format (JSON Schema)

Ensure:
1. Tasks are atomic and well-defined
2. Dependencies form a valid DAG (no cycles)
3. All tasks necessary to complete the goal are included
4. Tasks can be executed by available tools

Format as JSON array of tasks.
```

---

## Appendix B: Metrics and Observability

### B.1 Key Metrics

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `cognitive_goals_submitted_total` | Counter | Total goals submitted | - |
| `cognitive_goals_completed_total` | Counter | Goals by status | - |
| `cognitive_goal_queue_depth` | Gauge | Current goals in queue | > 100 |
| `cognitive_reasoning_latency_ms` | Histogram | Reasoning operation latency | P99 > 100ms |
| `cognitive_conflict_detection_latency_ms` | Histogram | Conflict detection latency | P99 > 500ms |
| `cognitive_schedule_recompute_latency_ms` | Histogram | Schedule update latency | P99 > 200ms |
| `cognitive_task_execution_duration_ms` | Histogram | Task execution time | - |
| `cognitive_principle_violations_total` | Counter | Principle violations by severity | BLOCK > 0 |
| `cognitive_retry_attempts_total` | Counter | Task retry attempts | - |

### B.2 Logging Standards

```python
# Structured logging for cognitive operations
logger.info(
    "goal_submitted",
    goal_id=goal.id,
    user_id=goal.user_id,
    computed_priority=goal.computed_priority,
    estimated_tasks=len(graph.nodes) if graph else None
)

logger.info(
    "reasoning_completed",
    trace_id=trace.trace_id,
    strategy=trace.strategy_used,
    steps=trace.total_steps,
    confidence=trace.confidence,
    duration_ms=duration
)

logger.warning(
    "principle_violation",
    principle_id=principle.id,
    severity=principle.severity,
    action_type=action.action_type,
    blocked=(principle.severity == PrincipleSeverity.BLOCK)
)
```

---

*End of Phase 2 Product Blueprint*

**Document Version**: 1.0
**Last Updated**: 2026-03-15
**Author**: Product Planning Architect Agent
**Reviewers**: AI OS Architecture Team
