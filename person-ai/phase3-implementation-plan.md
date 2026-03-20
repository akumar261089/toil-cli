# Phase 3: Agent Orchestration — Comprehensive Implementation Plan

> **Cognitive AI OS** · Weeks 8–11 · 5 Features · 35 Tasks · 20 Acceptance Tests
> **Generated**: 2026-03-17 · **Dependencies**: Phase 1 (Complete) + Phase 2 (Complete)

---

## Table of Contents

1. [Gap Analysis: Phase 1 & 2 Prerequisites](#1-gap-analysis-phase-1--2-prerequisites)
2. [Phase 3 Implementation Plan](#2-phase-3-implementation-plan)
3. [Unified Roadmap](#3-unified-roadmap)
4. [Risk Register](#4-risk-register)
5. [Appendices](#5-appendices)

---

## 1. Gap Analysis: Phase 1 & 2 Prerequisites

### 1.1 Phase 1 Addendum: Critical Gaps Status

| Gap Item | Status | Phase 3 Dependency | Action Required |
|----------|--------|-------------------|-----------------|
| **Task Queue Architecture (Redis Streams)** | Must Complete | CRITICAL - AgentBus uses this | Complete before Week 8 |
| **Model Streaming Interface** | Must Complete | HIGH - Agents need streaming | Complete before Week 8 |
| **Database Migration Strategy (Alembic)** | Must Complete | HIGH - Agent registry tables | Complete before Week 8 |
| **Async Context Propagation** | Must Complete | CRITICAL - Agent tracing | Complete before Week 8 |
| **Harm Classifier Failure Modes** | Must Complete | HIGH - Agent safety | Complete before Week 8 |
| **Error Handling Hierarchy** | Must Complete | CRITICAL - Agent recovery | Complete before Week 8 |
| **Observability Specifications** | Must Complete | HIGH - Agent monitoring | Complete before Week 8 |
| **Session Lifecycle Management** | Must Complete | CRITICAL - Agent sessions | Complete before Week 8 |

### 1.2 Phase 2: Cognitive Brain Prerequisites

| Feature | Status | Phase 3 Dependency | Action Required |
|---------|--------|-------------------|-----------------|
| **F2.1 Identity & Principles Engine** | Must Complete | CRITICAL - Agent behavior | Complete before Week 8 |
| **F2.2 Reasoning Engine (CoT, ToT, ReAct)** | Must Complete | CRITICAL - Agent cognition | Complete before Week 8 |
| **F2.3 Goal Manager with Priority Queue** | Must Complete | CRITICAL - Agent goals | Complete before Week 8 |
| **F2.4 Task Decomposer with DAG** | Must Complete | CRITICAL - Agent tasks | Complete before Week 8 |
| **F2.5 Task Scheduler with Batching** | Must Complete | CRITICAL - Agent execution | Complete before Week 8 |

### 1.3 Missing Tasks from Phase 1 Addendum

#### MT1.1: Task Queue Architecture (Redis Streams)
**Priority**: CRITICAL
**Estimated Duration**: 2 days
**Acceptance Criteria**:
- [ ] Redis Streams consumer groups implemented
- [ ] Task producer with XADD
- [ ] Task consumer with XREADGROUP
- [ ] Automatic claiming of stalled messages
- [ ] Task acknowledgment (XACK) on completion
- [ ] Dead letter queue for failed tasks (max 3 retries)

**Files to Create**:
```
ai_os/queue/
├── __init__.py
├── client.py          # TaskQueueClient ABC
├── redis_streams.py   # RedisStreams implementation
├── producer.py        # TaskProducer
├── consumer.py        # TaskConsumer with consumer groups
└── dead_letter.py     # DeadLetterQueue handler
```

#### MT1.2: Model Streaming Interface
**Priority**: CRITICAL
**Estimated Duration**: 1.5 days
**Acceptance Criteria**:
- [ ] Async generator interface for model responses
- [ ] Token-by-token streaming for all adapters
- [ ] SSE integration with streaming endpoint
- [ ] Backpressure handling
- [ ] Cancellation support

**Files to Modify**:
```
ai_os/core/
├── model_adapters.py   # Add streaming methods
└── streaming.py        # New streaming interface
```

#### MT1.3: Database Migration Strategy (Alembic)
**Priority**: HIGH
**Estimated Duration**: 1 day
**Acceptance Criteria**:
- [ ] Alembic initialized with proper directory structure
- [ ] Migration for existing Phase 1 tables
- [ ] Migration for Phase 2 tables
- [ ] Migration for Phase 3 tables (agents, skills, collaborations)
- [ ] Auto-migration on startup (dev mode)
- [ ] Migration testing in CI

**Files to Create**:
```
ai_os/migrations/
├── alembic.ini
├── env.py
├── script.py.mako
└── versions/
    ├── 001_initial.py
    ├── 002_phase2_cognitive.py
    └── 003_phase3_agents.py
```

#### MT1.4: Async Context Propagation
**Priority**: CRITICAL
**Estimated Duration**: 1.5 days
**Acceptance Criteria**:
- [ ] contextvars for request_id, session_id, agent_id
- [ ] Structlog integration with context
- [ ] Trace propagation across async boundaries
- [ ] Context preservation in task queues
- [ ] OpenTelemetry-compatible span context

**Files to Create/Modify**:
```
ai_os/observability/
├── __init__.py
├── context.py         # ContextVars manager
├── tracing.py         # Distributed tracing
└── logging.py         # Context-aware logging
```

#### MT1.5: Harm Classifier Failure Modes
**Priority**: HIGH
**Estimated Duration**: 1 day
**Acceptance Criteria**:
- [ ] Circuit breaker pattern for classifier failures
- [ ] Default "allow" with elevated logging on classifier timeout
- [ ] Fallback to rule-only classification on LLM failure
- [ ] Alert on classifier failure rate > 5%
- [ ] Manual override capability for emergencies

**Files to Modify**:
```
ai_os/safety/
├── harm_classifier.py   # Add failure mode handling
└── circuit_breaker.py   # New circuit breaker
```

#### MT1.6: Error Handling Hierarchy
**Priority**: CRITICAL
**Estimated Duration**: 1.5 days
**Acceptance Criteria**:
- [ ] Base exception hierarchy defined
- [ ] Retryable vs non-retryable classification
- [ ] Exponential backoff with jitter
- [ ] Error context propagation
- [ ] Structured error responses

**Files to Create**:
```
ai_os/exceptions/
├── __init__.py
├── base.py            # Base AIOSException
├── retryable.py       # RetryableException hierarchy
├── fatal.py           # FatalException hierarchy
└── classification.py  # Error classifier
```

#### MT1.7: Observability Specifications
**Priority**: HIGH
**Estimated Duration**: 2 days
**Acceptance Criteria**:
- [ ] Prometheus metrics endpoint
- [ ] Custom metrics: agent_count, task_duration, collaboration_count
- [ ] Distributed tracing with OpenTelemetry
- [ ] Structured logging correlation
- [ ] Health check endpoint enhancements
- [ ] Dashboard configuration (Grafana)

**Files to Create**:
```
ai_os/observability/
├── metrics.py         # Prometheus metrics
├── health.py          # Enhanced health checks
└── dashboards/
    └── grafana.json   # Grafana dashboard config
```

#### MT1.8: Session Lifecycle Management
**Priority**: CRITICAL
**Estimated Duration**: 1.5 days
**Acceptance Criteria**:
- [ ] Session state machine (created, active, paused, terminated)
- [ ] Automatic session expiry
- [ ] Session persistence across restarts
- [ ] Session resource cleanup
- [ ] Session migration between workers

**Files to Modify**:
```
ai_os/api/
└── session.py         # Enhanced SessionManager
```

### 1.4 Missing Tasks from Phase 2

#### MT2.1: Identity & Principles Engine Completion
**Priority**: CRITICAL
**Estimated Duration**: 2 days
**Acceptance Criteria**:
- [ ] Identity configuration system
- [ ] Principles validation
- [ ] Identity-aware prompt injection
- [ ] Multi-identity support
- [ ] Identity switching at runtime

#### MT2.2: Reasoning Engine Completion
**Priority**: CRITICAL
**Estimated Duration**: 3 days
**Acceptance Criteria**:
- [ ] Chain of Thought (CoT) implementation
- [ ] Tree of Thoughts (ToT) implementation
- [ ] ReAct pattern implementation
- [ ] Reasoning strategy selection
- [ ] Reasoning trace storage

#### MT2.3: Goal Manager Completion
**Priority**: CRITICAL
**Estimated Duration**: 2 days
**Acceptance Criteria**:
- [ ] Priority queue implementation
- [ ] Goal conflict detection
- [ ] Goal dependency tracking
- [ ] Goal state machine
- [ ] Goal progress tracking

#### MT2.4: Task Decomposer Completion
**Priority**: CRITICAL
**Estimated Duration**: 2 days
**Acceptance Criteria**:
- [ ] DAG-based task decomposition
- [ ] Dependency graph construction
- [ ] Cycle detection
- [ ] Task estimation
- [ ] Subtask assignment

#### MT2.5: Task Scheduler Completion
**Priority**: CRITICAL
**Estimated Duration**: 2 days
**Acceptance Criteria**:
- [ ] Deadline-aware scheduling
- [ ] Resource-aware batching
- [ ] Priority-based execution
- [ ] Schedule optimization
- [ ] Schedule visualization

---

## 2. Phase 3 Implementation Plan

### 2.1 Executive Summary

Phase 3 transforms the Cognitive AI OS from a single-agent system into a **multi-agent orchestration platform**. Building on Phase 1's infrastructure and Phase 2's cognitive capabilities, Phase 3 introduces:

- **5 Specialized Agent Types**: Research, Coding, Planning, Testing, Data
- **LangGraph State Machines**: Deterministic agent lifecycle management
- **Agent Collaboration**: AgentBus for message passing + SharedWorkspace for state sharing
- **Skill System**: Composable capabilities with caching and evaluation
- **Agent Monitoring**: Heartbeat, health tracking, and automatic recovery

**At the end of Week 11, the system can:**
- Instantiate and manage multiple concurrent agents
- Route tasks to appropriate agent types based on goal analysis
- Enable agent-to-agent collaboration for complex tasks
- Compose skills dynamically for novel capabilities
- Monitor agent health and recover from failures
- Execute multi-agent workflows with LangGraph orchestration

### 2.2 Build Order

```
Pre-Phase 3 (Complete First):
├── Phase 1 Addendum gaps (MT1.1 - MT1.8)
└── Phase 2 completion (MT2.1 - MT2.5)

Phase 3 Build Sequence:
Week 8:
├── Day 1-2: Agent base classes + lifecycle
├── Day 3-4: Agent registry + manager
└── Day 5: ResearchAgent implementation

Week 9:
├── Day 6-7: LangGraph state machine setup
├── Day 8-9: Agent state transitions
└── Day 10: CodingAgent + PlanningAgent

Week 10:
├── Day 11-12: AgentBus (message passing)
├── Day 13: SharedWorkspace (state sharing)
├── Day 14: Skill registry + invoker
└── Day 15: TestingAgent + DataAgent

Week 11:
├── Day 16-17: Skill composer + cache + evaluator
├── Day 18-19: Agent monitor + heartbeat
└── Day 20: Integration + multi-agent demo
```

### 2.3 Repository Structure

```
ai_os/
├── agents/                          # NEW: Agent system
│   ├── __init__.py
│   ├── base.py                      # Agent ABC, AgentState enum
│   ├── lifecycle.py                 # Agent lifecycle manager
│   ├── registry.py                  # AgentRegistry
│   ├── manager.py                   # AgentManager
│   ├── factory.py                   # AgentFactory
│   ├── types/                       # Agent implementations
│   │   ├── __init__.py
│   │   ├── research.py              # ResearchAgent
│   │   ├── coding.py                # CodingAgent
│   │   ├── planning.py              # PlanningAgent
│   │   ├── testing.py               # TestingAgent
│   │   └── data.py                  # DataAgent
│   └── prompts/                     # Agent-specific prompts
│       ├── research.yaml
│       ├── coding.yaml
│       ├── planning.yaml
│       ├── testing.yaml
│       └── data.yaml
│
├── orchestration/                   # NEW: LangGraph orchestration
│   ├── __init__.py
│   ├── graph.py                     # LangGraph setup
│   ├── state.py                     # AgentState dataclass
│   ├── nodes.py                     # Graph node definitions
│   ├── edges.py                     # Transition conditions
│   ├── workflows.py                 # Predefined workflows
│   └── checkpoints.py               # State persistence
│
├── collaboration/                   # NEW: Agent collaboration
│   ├── __init__.py
│   ├── bus.py                       # AgentBus (message broker)
│   ├── messages.py                  # Message types
│   ├── workspace.py                 # SharedWorkspace
│   ├── subscriptions.py             # Pub/sub management
│   └── protocols.py                 # Collaboration protocols
│
├── skills/                          # NEW: Skill system
│   ├── __init__.py
│   ├── base.py                      # Skill ABC
│   ├── registry.py                  # SkillRegistry
│   ├── invoker.py                   # SkillInvoker
│   ├── composer.py                  # SkillComposer
│   ├── cache.py                     # SkillCache
│   ├── evaluator.py                 # SkillEvaluator
│   ├── catalog/                     # Built-in skills
│   │   ├── __init__.py
│   │   ├── web_search.py
│   │   ├── code_analysis.py
│   │   ├── data_processing.py
│   │   ├── file_operations.py
│   │   └── math_computation.py
│   └── manifests/                   # Skill definitions
│       └── *.yaml
│
├── monitoring/                      # NEW: Agent monitoring
│   ├── __init__.py
│   ├── monitor.py                   # AgentMonitor
│   ├── heartbeat.py                 # HeartbeatManager
│   ├── health.py                    # Health checks
│   ├── metrics.py                   # Agent metrics
│   └── recovery.py                  # Auto-recovery
│
├── api/                             # EXTENDED
│   ├── agents.py                    # NEW: Agent API routes
│   ├── skills.py                    # NEW: Skill API routes
│   ├── collaborations.py            # NEW: Collaboration routes
│   └── monitoring.py                # NEW: Monitoring routes
│
└── tests/                           # EXTENDED
    ├── agents/                      # Agent tests
    ├── orchestration/               # LangGraph tests
    ├── collaboration/               # Collaboration tests
    ├── skills/                      # Skill system tests
    └── monitoring/                  # Monitoring tests
```

### 2.4 Week-by-Week Plan

#### Week 8 — Agent Base, Registry, Manager

**Day 1-2: Agent Base Classes**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 8.1.1 | Define `Agent` ABC | 4h | ABC with `run()`, `pause()`, `resume()`, `terminate()` methods |
| 8.1.2 | Define `AgentState` enum | 2h | States: IDLE, RUNNING, PAUSED, TERMINATED, ERROR |
| 8.1.3 | Define `AgentConfig` dataclass | 3h | Pydantic model with validation |
| 8.1.4 | Define `AgentContext` dataclass | 3h | Context: session_id, goal, memory, tools |
| 8.1.5 | Implement base agent methods | 4h | State transition validation, logging |
| 8.1.6 | Write unit tests | 4h | 100% coverage of base classes |

**Day 3-4: Agent Registry + Manager**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 8.2.1 | Implement `AgentRegistry` | 6h | Register, unregister, get, list agents |
| 8.2.2 | Implement `AgentManager` | 6h | Lifecycle management, resource allocation |
| 8.2.3 | Implement `AgentFactory` | 4h | Factory for creating agent instances |
| 8.2.4 | Add agent persistence | 4h | Save/load agent state to database |
| 8.2.5 | Write integration tests | 4h | Registry/manager integration tests |

**Day 5: ResearchAgent Implementation**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 8.3.1 | Define ResearchAgent capabilities | 3h | Web search, document analysis, synthesis |
| 8.3.2 | Implement ResearchAgent | 6h | Full agent implementation |
| 8.3.3 | Create research prompts | 2h | YAML prompt templates |
| 8.3.4 | Write tests | 3h | Unit + integration tests |

#### Week 9 — LangGraph State Machines

**Day 6-7: LangGraph Setup**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 9.1.1 | Install LangGraph dependencies | 1h | langgraph, langchain-core |
| 9.1.2 | Define graph state schema | 4h | Pydantic state model |
| 9.1.3 | Implement graph builder | 6h | Dynamic graph construction |
| 9.1.4 | Define node types | 4h | AgentNode, ToolNode, DecisionNode |
| 9.1.5 | Implement checkpointing | 3h | State persistence for recovery |

**Day 8-9: State Transitions**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 9.2.1 | Define transition conditions | 4h | Edge condition functions |
| 9.2.2 | Implement state machine | 6h | Full state transition logic |
| 9.2.3 | Add error handling | 4h | Error state transitions |
| 9.2.4 | Implement pause/resume | 4h | Pause/resume in graph |
| 9.2.5 | Write state machine tests | 2h | Transition coverage tests |

**Day 10: CodingAgent + PlanningAgent**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 9.3.1 | Implement CodingAgent | 6h | Code generation, analysis, refactoring |
| 9.3.2 | Implement PlanningAgent | 6h | Task decomposition, scheduling |
| 9.3.3 | Create agent prompts | 2h | YAML prompt templates |
| 9.3.4 | Write tests | 4h | Unit + integration tests |

#### Week 10 — Collaboration Engine + Skill System

**Day 11-12: AgentBus**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 10.1.1 | Define message types | 3h | Request, Response, Event, Command |
| 10.1.2 | Implement AgentBus | 6h | Async message broker |
| 10.1.3 | Add pub/sub support | 4h | Topic-based messaging |
| 10.1.4 | Implement message routing | 4h | Direct and broadcast routing |
| 10.1.5 | Add message persistence | 3h | Redis-backed message queue |

**Day 13: SharedWorkspace**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 10.2.1 | Define workspace schema | 3h | Shared state structure |
| 10.2.2 | Implement SharedWorkspace | 6h | CRUD operations, locking |
| 10.2.3 | Add conflict resolution | 4h | Last-write-wins + vector clocks |
| 10.2.4 | Write tests | 3h | Concurrency tests |

**Day 14: Skill Registry + Invoker**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 10.3.1 | Define `Skill` ABC | 3h | Skill interface definition |
| 10.3.2 | Implement SkillRegistry | 5h | Register, discover, version skills |
| 10.3.3 | Implement SkillInvoker | 5h | Execute skills with args |
| 10.3.4 | Create built-in skills | 4h | 5 built-in skill implementations |
| 10.3.5 | Write tests | 3h | Registry + invoker tests |

**Day 15: TestingAgent + DataAgent**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 10.4.1 | Implement TestingAgent | 6h | Test generation, execution, reporting |
| 10.4.2 | Implement DataAgent | 6h | Data loading, transformation, analysis |
| 10.4.3 | Create agent prompts | 2h | YAML prompt templates |
| 10.4.4 | Write tests | 4h | Unit + integration tests |

#### Week 11 — Skill Composer, Monitor, Integration

**Day 16-17: Skill Composer + Cache + Evaluator**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 11.1.1 | Implement SkillComposer | 6h | Compose skills into workflows |
| 11.1.2 | Implement SkillCache | 5h | Redis-based skill result caching |
| 11.1.3 | Implement SkillEvaluator | 5h | Evaluate skill effectiveness |
| 11.1.4 | Add skill versioning | 2h | Version management |
| 11.1.5 | Write tests | 4h | Composer + cache + evaluator tests |

**Day 18-19: Agent Monitor + Heartbeat**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 11.2.1 | Implement HeartbeatManager | 4h | Heartbeat tracking, timeout detection |
| 11.2.2 | Implement AgentMonitor | 6h | Health monitoring, metrics collection |
| 11.2.3 | Implement auto-recovery | 4h | Restart failed agents |
| 11.2.4 | Add alerting | 3h | Alert on agent failures |
| 11.2.5 | Create monitoring dashboard | 3h | Real-time agent status |

**Day 20: Integration + Multi-Agent Demo**

| Task | Description | Duration | Acceptance Criteria |
|------|-------------|----------|---------------------|
| 11.3.1 | API integration | 4h | All endpoints wired |
| 11.3.2 | End-to-end tests | 4h | Full workflow tests |
| 11.3.3 | Multi-agent demo | 4h | Working demo script |
| 11.3.4 | Documentation | 4h | API docs, README updates |
| 11.3.5 | Load testing | 4h | 50 concurrent agents |

### 2.5 Feature Specifications

#### F3.1 Agent Manager + Registry

**Purpose**: Centralized management of agent lifecycle, discovery, and resource allocation.

**Components**:
- `AgentRegistry`: In-memory + persistent agent catalog
- `AgentManager`: Lifecycle operations (create, start, pause, resume, terminate)
- `AgentFactory`: Agent instantiation with dependency injection

**Data Model**:
```python
class AgentConfig(BaseModel):
    agent_id: str
    agent_type: AgentType  # RESEARCH | CODING | PLANNING | TESTING | DATA
    name: str
    description: str
    max_memory_mb: int = 512
    timeout_seconds: int = 300
    skills: list[str] = []
    permissions: list[str] = []
    identity_profile: str = "default"

class AgentState(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    TERMINATED = "terminated"
    ERROR = "error"

class AgentInstance(BaseModel):
    agent_id: str
    config: AgentConfig
    state: AgentState
    current_task: str | None
    created_at: datetime
    last_heartbeat: datetime
    memory_usage_mb: float
    cpu_usage_percent: float
```

**API Endpoints**:
```
POST   /agents                    Create new agent
GET    /agents                    List all agents
GET    /agents/{id}               Get agent details
PUT    /agents/{id}/state         Update agent state (pause/resume)
DELETE /agents/{id}               Terminate agent
GET    /agents/{id}/logs          Get agent logs
POST   /agents/{id}/tasks         Assign task to agent
```

**Acceptance Criteria**:
- [ ] Can create 100 agents concurrently without error
- [ ] Agent state transitions are atomic and logged
- [ ] Agent registry persists across restarts
- [ ] Resource limits are enforced (memory, CPU)
- [ ] Agent logs are queryable via API

#### F3.2 LangGraph State Machine Orchestration

**Purpose**: Deterministic, visualizable workflow orchestration for agent execution.

**Components**:
- `OrchestrationGraph`: LangGraph workflow definition
- `StateManager`: State persistence and checkpointing
- `NodeExecutor`: Node execution with error handling
- `TransitionRouter`: Conditional edge routing

**Graph Structure**:
```python
class AgentGraphState(TypedDict):
    messages: list[BaseMessage]
    current_agent: str | None
    task_queue: list[Task]
    shared_context: dict
    execution_history: list[ExecutionStep]
    error_count: int
    status: str  # "running" | "paused" | "completed" | "error"

# Graph nodes
Nodes:
- analyze_goal: Goal analysis and agent selection
- dispatch_agent: Route to specific agent
- execute_agent: Run agent with task
- handle_result: Process agent output
- check_completion: Determine if workflow complete
- error_handler: Handle and recover from errors
```

**Workflow Types**:
1. **Sequential**: Agent A → Agent B → Agent C
2. **Parallel**: Agent A forks to B and C simultaneously
3. **Conditional**: Agent A routes to B or C based on output
4. **Iterative**: Agent A loops until condition met
5. **Collaborative**: Multiple agents work on shared workspace

**Acceptance Criteria**:
- [ ] Can define and execute all 5 workflow types
- [ ] State checkpoints every 5 seconds
- [ ] Can pause and resume workflow execution
- [ ] Error handling routes to recovery node
- [ ] Workflow visualization export (Mermaid diagram)

#### F3.3 Agent Collaboration Engine

**Purpose**: Enable agents to communicate and share state for complex multi-agent tasks.

**Components**:
- `AgentBus`: Message broker for agent-to-agent communication
- `SharedWorkspace`: Distributed state store for collaboration
- `MessageRouter`: Intelligent message routing
- `CollaborationProtocol`: Predefined collaboration patterns

**Message Types**:
```python
class Message(BaseModel):
    message_id: str
    sender_id: str
    recipient_id: str | None  # None = broadcast
    message_type: MessageType  # REQUEST | RESPONSE | EVENT | COMMAND
    payload: dict
    timestamp: datetime
    correlation_id: str | None  # For request/response pairing

class CollaborationSession(BaseModel):
    session_id: str
    participants: list[str]
    shared_workspace_id: str
    protocol: CollaborationProtocol
    created_at: datetime
    status: str
```

**Collaboration Protocols**:
1. **Request-Response**: Agent A asks Agent B for information
2. **Publish-Subscribe**: Agent publishes event, subscribers react
3. **Consensus**: Multiple agents vote on decision
4. **Delegation**: Agent delegates subtask to another agent
5. **Peer Review**: Agent reviews another agent's output

**Acceptance Criteria**:
- [ ] Message delivery within 100ms P99
- [ ] SharedWorkspace supports concurrent access from 10 agents
- [ ] All collaboration sessions are logged
- [ ] Can recover from agent failure during collaboration
- [ ] Protocol violations are detected and reported

#### F3.4 Skill System

**Purpose**: Composable, reusable capabilities that agents can invoke and combine.

**Components**:
- `SkillRegistry`: Catalog of available skills
- `SkillInvoker`: Execute skills with parameter validation
- `SkillComposer`: Combine skills into workflows
- `SkillCache`: Cache skill results for efficiency
- `SkillEvaluator`: Assess skill performance

**Skill Definition**:
```python
class Skill(BaseModel):
    skill_id: str
    name: str
    description: str
    version: str
    input_schema: dict  # JSON Schema
    output_schema: dict  # JSON Schema
    required_permissions: list[str]
    estimated_cost_usd: float
    average_duration_ms: int
    cacheable: bool = True
    composable: bool = True

class SkillInvocation(BaseModel):
    invocation_id: str
    skill_id: str
    agent_id: str
    parameters: dict
    context: dict
    timestamp: datetime
```

**Built-in Skills (Phase 3)**:
| Skill | Description | Agent Types |
|-------|-------------|-------------|
| web_search | Search the web | Research, Planning |
| code_analysis | Analyze code structure | Coding, Testing |
| code_generate | Generate code from spec | Coding |
| data_load | Load data from various sources | Data |
| data_transform | Transform data formats | Data |
| file_read | Read file contents | All |
| file_write | Write file contents | Coding, Data |
| math_compute | Mathematical computations | All |
| test_generate | Generate test cases | Testing |
| test_execute | Execute test suites | Testing |

**Skill Composition Example**:
```yaml
composite_skill: analyze_and_refactor
steps:
  - skill: code_analysis
    output_as: analysis
  - skill: code_generate
    input:
      context: "{{analysis}}"
      task: "refactor"
    output_as: refactored_code
  - skill: test_generate
    input:
      code: "{{refactored_code}}"
    output_as: tests
```

**Acceptance Criteria**:
- [ ] Can register and invoke 50+ skills
- [ ] Skill composition executes steps in order
- [ ] Skill cache hit rate > 80% for repeated calls
- [ ] Skill evaluator tracks success rate per skill
- [ ] Skills can be versioned and rolled back

#### F3.5 Agent Monitor + Heartbeat

**Purpose**: Real-time monitoring of agent health, performance, and automatic recovery.

**Components**:
- `HeartbeatManager`: Track agent liveness
- `AgentMonitor`: Collect metrics and health status
- `RecoveryManager`: Automatic failure recovery
- `AlertManager`: Notify on critical issues

**Metrics Collected**:
```python
class AgentMetrics(BaseModel):
    agent_id: str
    timestamp: datetime
    cpu_percent: float
    memory_mb: float
    tasks_completed: int
    tasks_failed: int
    average_task_duration_ms: float
    last_heartbeat: datetime
    heartbeat_latency_ms: float
    error_rate: float
    skill_invocations: dict[str, int]
```

**Health States**:
- **Healthy**: Heartbeat < 5s, error rate < 1%
- **Degraded**: Heartbeat 5-30s, error rate 1-5%
- **Unhealthy**: Heartbeat > 30s or error rate > 5%
- **Dead**: Heartbeat > 60s

**Recovery Actions**:
1. **Restart**: Terminate and recreate agent
2. **Migrate**: Move agent to different worker
3. **Escalate**: Alert human operator
4. **Degrade**: Reduce agent capabilities

**Acceptance Criteria**:
- [ ] Heartbeat received from all agents every 5 seconds
- [ ] Dead agents detected within 60 seconds
- [ ] Automatic restart of failed agents
- [ ] Metrics exposed on Prometheus endpoint
- [ ] Dashboard shows real-time agent status

### 2.6 Agent Specifications

#### ResearchAgent

**Role**: Information gathering and synthesis

**Capabilities**:
- Web search and content extraction
- Document analysis and summarization
- Multi-source information synthesis
- Fact verification
- Research report generation

**Skills**:
- web_search
- file_read
- data_load
- math_compute

**Prompt Strategy**:
- System prompt emphasizes thoroughness and citation
- Uses CoT for complex research questions
- Maintains research context across searches

**State Machine**:
```
IDLE → RECEIVE_GOAL → PLAN_RESEARCH → EXECUTE_SEARCH → SYNTHESIZE → REPORT → IDLE
```

#### CodingAgent

**Role**: Code generation, analysis, and refactoring

**Capabilities**:
- Code generation from specifications
- Code review and analysis
- Refactoring and optimization
- Documentation generation
- Test-aware development

**Skills**:
- code_generate
- code_analysis
- file_read
- file_write
- test_generate

**Prompt Strategy**:
- System prompt includes language-specific best practices
- Uses ReAct pattern for tool use
- Maintains code context across files

**State Machine**:
```
IDLE → RECEIVE_SPEC → ANALYZE_CODEBASE → GENERATE → REVIEW → TEST → COMMIT → IDLE
```

#### PlanningAgent

**Role**: Task decomposition and execution planning

**Capabilities**:
- Goal decomposition into subtasks
- Dependency analysis
- Resource estimation
- Schedule optimization
- Plan adaptation

**Skills**:
- web_search
- file_read
- math_compute

**Prompt Strategy**:
- System prompt emphasizes structured thinking
- Uses ToT for exploring multiple plans
- Maintains plan history for adaptation

**State Machine**:
```
IDLE → RECEIVE_GOAL → DECOMPOSE → ANALYZE_DEPS → ESTIMATE → SCHEDULE → EXECUTE → IDLE
```

#### TestingAgent

**Role**: Test generation, execution, and reporting

**Capabilities**:
- Test case generation
- Test execution
- Coverage analysis
- Failure diagnosis
- Test report generation

**Skills**:
- test_generate
- test_execute
- code_analysis
- file_read
- file_write

**Prompt Strategy**:
- System prompt emphasizes edge case coverage
- Uses CoT for test scenario generation
- Maintains test history for regression

**State Machine**:
```
IDLE → RECEIVE_TARGET → ANALYZE_CODE → GENERATE_TESTS → EXECUTE → ANALYZE_RESULTS → REPORT → IDLE
```

#### DataAgent

**Role**: Data processing, analysis, and transformation

**Capabilities**:
- Data loading from various sources
- Data cleaning and validation
- Data transformation
- Statistical analysis
- Visualization generation

**Skills**:
- data_load
- data_transform
- file_read
- file_write
- math_compute

**Prompt Strategy**:
- System prompt emphasizes data quality
- Uses CoT for complex transformations
- Maintains data lineage

**State Machine**:
```
IDLE → RECEIVE_DATA_SPEC → LOAD → VALIDATE → TRANSFORM → ANALYZE → EXPORT → IDLE
```

### 2.7 Data Models & Schemas

#### Database Schema (Alembic Migration 003)

```sql
-- Agents table
CREATE TABLE agents (
    agent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_type VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    config JSONB NOT NULL DEFAULT '{}',
    state VARCHAR(50) NOT NULL DEFAULT 'idle',
    current_task_id UUID,
    session_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_heartbeat TIMESTAMPTZ,
    memory_usage_mb FLOAT DEFAULT 0,
    cpu_usage_percent FLOAT DEFAULT 0,
    FOREIGN KEY (session_id) REFERENCES sessions(id),
    FOREIGN KEY (current_task_id) REFERENCES tasks(id)
);

CREATE INDEX idx_agents_session ON agents(session_id);
CREATE INDEX idx_agents_state ON agents(state);
CREATE INDEX idx_agents_type ON agents(agent_type);

-- Agent logs table
CREATE TABLE agent_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID NOT NULL,
    level VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (agent_id) REFERENCES agents(agent_id) ON DELETE CASCADE
);

CREATE INDEX idx_agent_logs_agent ON agent_logs(agent_id);
CREATE INDEX idx_agent_logs_time ON agent_logs(created_at);

-- Skills table
CREATE TABLE skills (
    skill_id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    version VARCHAR(50) NOT NULL,
    input_schema JSONB NOT NULL,
    output_schema JSONB NOT NULL,
    required_permissions TEXT[],
    estimated_cost_usd FLOAT,
    average_duration_ms INT,
    cacheable BOOLEAN DEFAULT TRUE,
    composable BOOLEAN DEFAULT TRUE,
    implementation_module VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Skill invocations table
CREATE TABLE skill_invocations (
    invocation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_id VARCHAR(255) NOT NULL,
    agent_id UUID NOT NULL,
    parameters JSONB NOT NULL,
    result JSONB,
    error TEXT,
    duration_ms INT,
    cache_hit BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id),
    FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
);

CREATE INDEX idx_skill_invocations_agent ON skill_invocations(agent_id);
CREATE INDEX idx_skill_invocations_skill ON skill_invocations(skill_id);
CREATE INDEX idx_skill_invocations_time ON skill_invocations(created_at);

-- Collaboration sessions table
CREATE TABLE collaboration_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    protocol VARCHAR(50) NOT NULL,
    shared_workspace_id VARCHAR(255),
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMPTZ
);

-- Collaboration participants table
CREATE TABLE collaboration_participants (
    session_id UUID NOT NULL,
    agent_id UUID NOT NULL,
    role VARCHAR(50) NOT NULL,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    left_at TIMESTAMPTZ,
    PRIMARY KEY (session_id, agent_id),
    FOREIGN KEY (session_id) REFERENCES collaboration_sessions(session_id),
    FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
);

-- Messages table (AgentBus)
CREATE TABLE messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    sender_id UUID NOT NULL,
    recipient_id UUID,
    message_type VARCHAR(50) NOT NULL,
    payload JSONB NOT NULL,
    correlation_id UUID,
    delivered BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (session_id) REFERENCES collaboration_sessions(session_id),
    FOREIGN KEY (sender_id) REFERENCES agents(agent_id)
);

CREATE INDEX idx_messages_session ON messages(session_id);
CREATE INDEX idx_messages_sender ON messages(sender_id);
CREATE INDEX idx_messages_recipient ON messages(recipient_id);
CREATE INDEX idx_messages_correlation ON messages(correlation_id);

-- Orchestration checkpoints table
CREATE TABLE orchestration_checkpoints (
    checkpoint_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workflow_id VARCHAR(255) NOT NULL,
    thread_id VARCHAR(255) NOT NULL,
    parent_checkpoint_id UUID,
    state JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (parent_checkpoint_id) REFERENCES orchestration_checkpoints(checkpoint_id)
);

CREATE INDEX idx_checkpoints_workflow ON orchestration_checkpoints(workflow_id);
CREATE INDEX idx_checkpoints_thread ON orchestration_checkpoints(thread_id);
```

#### Redis Schema

```
# Agent heartbeat
agent:{agent_id}:heartbeat -> timestamp

# Agent state cache
agent:{agent_id}:state -> JSON

# Shared workspace
workspace:{session_id}:{key} -> JSON

# Message queues (AgentBus)
bus:{session_id}:inbox:{agent_id} -> Stream
bus:{session_id}:broadcast -> Stream

# Skill cache
skill:{skill_id}:{hash(params)} -> JSON

# Orchestration checkpoints
langgraph:{workflow_id}:{thread_id}:checkpoints -> Stream

# Agent metrics (time-series)
metrics:agent:{agent_id}:{metric_name} -> TimeSeries
```

### 2.8 API Endpoints

#### Agent Management

```yaml
# Create agent
POST /api/v1/agents
Request:
  agent_type: string  # research | coding | planning | testing | data
  name: string
  description: string
  config: object
Response:
  agent_id: string
  status: string
  created_at: datetime

# List agents
GET /api/v1/agents
Query:
  agent_type: string (optional)
  state: string (optional)
  session_id: string (optional)
Response:
  agents: Agent[]
  total: int

# Get agent
GET /api/v1/agents/{agent_id}
Response:
  agent: Agent
  metrics: AgentMetrics
  current_task: Task | null

# Update agent state
PUT /api/v1/agents/{agent_id}/state
Request:
  state: string  # pause | resume | terminate
Response:
  agent_id: string
  previous_state: string
  current_state: string

# Assign task to agent
POST /api/v1/agents/{agent_id}/tasks
Request:
  goal: string
  context: object
Response:
  task_id: string
  status: string

# Get agent logs
GET /api/v1/agents/{agent_id}/logs
Query:
  level: string (optional)
  since: datetime (optional)
  limit: int (default 100)
Response:
  logs: AgentLog[]
```

#### Skill Management

```yaml
# List skills
GET /api/v1/skills
Query:
  agent_type: string (optional)
  cacheable: boolean (optional)
Response:
  skills: Skill[]

# Get skill
GET /api/v1/skills/{skill_id}
Response:
  skill: Skill
  invocation_count: int
  average_duration_ms: float
  success_rate: float

# Invoke skill
POST /api/v1/skills/{skill_id}/invoke
Request:
  agent_id: string
  parameters: object
  context: object
Response:
  invocation_id: string
  result: object
  duration_ms: int
  cache_hit: boolean

# Compose skills
POST /api/v1/skills/compose
Request:
  name: string
  steps: SkillInvocationStep[]
Response:
  composite_skill_id: string
  estimated_duration_ms: int
```

#### Collaboration

```yaml
# Create collaboration session
POST /api/v1/collaborations
Request:
  name: string
  protocol: string  # request_response | pub_sub | consensus | delegation | peer_review
  participant_ids: string[]
Response:
  session_id: string
  shared_workspace_id: string

# Send message
POST /api/v1/collaborations/{session_id}/messages
Request:
  sender_id: string
  recipient_id: string (optional, null = broadcast)
  message_type: string
  payload: object
  correlation_id: string (optional)
Response:
  message_id: string
  delivered: boolean

# Get messages
GET /api/v1/collaborations/{session_id}/messages
Query:
  agent_id: string (optional)
  since: datetime (optional)
  limit: int (default 100)
Response:
  messages: Message[]

# Read shared workspace
GET /api/v1/collaborations/{session_id}/workspace/{key}
Response:
  key: string
  value: any
  version: int
  updated_at: datetime

# Write shared workspace
PUT /api/v1/collaborations/{session_id}/workspace/{key}
Request:
  value: any
  expected_version: int (optional, for CAS)
Response:
  key: string
  version: int
  updated_at: datetime
```

#### Orchestration

```yaml
# Create workflow
POST /api/v1/workflows
Request:
  name: string
  workflow_type: string  # sequential | parallel | conditional | iterative | collaborative
  agents: WorkflowAgentConfig[]
  edges: WorkflowEdge[]
Response:
  workflow_id: string
  status: string

# Execute workflow
POST /api/v1/workflows/{workflow_id}/execute
Request:
  initial_state: object
  goal: string
Response:
  execution_id: string
  status: string

# Get workflow state
GET /api/v1/workflows/{workflow_id}/executions/{execution_id}
Response:
  execution_id: string
  current_state: object
  current_node: string
  status: string
  progress_percent: float

# Pause workflow
PUT /api/v1/workflows/{workflow_id}/executions/{execution_id}/pause
Response:
  execution_id: string
  status: paused

# Resume workflow
PUT /api/v1/workflows/{workflow_id}/executions/{execution_id}/resume
Response:
  execution_id: string
  status: running
```

#### Monitoring

```yaml
# Get agent metrics
GET /api/v1/monitoring/agents/{agent_id}/metrics
Query:
  since: datetime
  metric_names: string[] (optional)
Response:
  agent_id: string
  metrics: TimeSeriesData[]

# Get system metrics
GET /api/v1/monitoring/system
Response:
  total_agents: int
  active_agents: int
  healthy_agents: int
  degraded_agents: int
  unhealthy_agents: int
  total_tasks_completed: int
  total_tasks_failed: int
  average_task_duration_ms: float

# Get alerts
GET /api/v1/monitoring/alerts
Query:
  severity: string (optional)
  acknowledged: boolean (optional)
Response:
  alerts: Alert[]

# Acknowledge alert
PUT /api/v1/monitoring/alerts/{alert_id}/acknowledge
Request:
  acknowledged_by: string
  notes: string
Response:
  alert_id: string
  acknowledged_at: datetime
```

### 2.9 Testing Strategy

#### Unit Tests

| Component | Test Coverage | Key Tests |
|-----------|--------------|-----------|
| Agent Base | 100% | State transitions, lifecycle methods |
| Agent Registry | 100% | Register, unregister, get, list |
| Agent Manager | 100% | Create, start, pause, resume, terminate |
| AgentBus | 100% | Send, receive, broadcast, routing |
| SharedWorkspace | 100% | CRUD, locking, conflict resolution |
| Skill Registry | 100% | Register, discover, version |
| Skill Invoker | 100% | Execute, validate, error handling |
| Skill Composer | 100% | Compose, execute workflows |
| Skill Cache | 100% | Get, set, invalidate, TTL |
| Heartbeat Manager | 100% | Track, timeout detection |
| Agent Monitor | 100% | Metrics collection, health assessment |

#### Integration Tests

| Scenario | Description |
|----------|-------------|
| Agent Lifecycle | Create → Start → Pause → Resume → Terminate |
| Multi-Agent Creation | Create 50 agents concurrently |
| Agent Collaboration | Two agents collaborate on shared task |
| Skill Invocation | Agent invokes skill, validates result |
| Skill Composition | Composite skill executes all steps |
| Workflow Execution | Sequential workflow with 3 agents |
| Workflow Pause/Resume | Pause mid-execution, resume, complete |
| Workflow Recovery | Simulate failure, recover from checkpoint |
| Heartbeat Failure | Agent stops heartbeating, detected, recovered |
| Message Broadcasting | Broadcast to 10 agents, all receive |

#### End-to-End Tests

| Test | Description | Expected Duration |
|------|-------------|-------------------|
| Research Workflow | ResearchAgent researches topic, generates report | 30s |
| Code Review Workflow | CodingAgent reviews code, TestingAgent generates tests | 45s |
| Planning Workflow | PlanningAgent decomposes goal, assigns to agents | 20s |
| Multi-Agent Collaboration | 5 agents collaborate on complex task | 60s |
| Failure Recovery | Kill agent mid-task, verify recovery | 30s |
| Load Test | 50 concurrent agents, 100 tasks | 5min |

#### Performance Benchmarks

| Metric | Target | Test Method |
|--------|--------|-------------|
| Agent creation | < 100ms | Create 100 agents, measure p99 |
| Message delivery | < 50ms P99 | Send 1000 messages, measure latency |
| Skill invocation | < 200ms | Invoke skill 100 times, measure p99 |
| Workflow startup | < 500ms | Start 50 workflows, measure p99 |
| Heartbeat detection | < 60s | Stop heartbeats, measure detection time |
| Concurrent agents | 100 | Run 100 agents simultaneously |

### 2.10 Technology Stack Additions

| Component | Technology | Purpose |
|-----------|------------|---------|
| Agent Orchestration | LangGraph 0.0.x | State machine workflows |
| Message Broker | Redis Streams | AgentBus implementation |
| State Persistence | PostgreSQL + Redis | Checkpoints, shared workspace |
| Metrics | Prometheus | Metrics collection |
| Visualization | Mermaid.js | Workflow diagrams |
| Testing | pytest-asyncio | Async test support |

**pyproject.toml additions**:
```toml
[tool.poetry.dependencies]
langgraph = "^0.0.50"
langchain-core = "^0.1.0"
prometheus-client = "^0.19"

[tool.poetry.dev-dependencies]
pytest-timeout = "^2.2"
```

---

## 3. Unified Roadmap

### 3.1 Complete Timeline

```
Phase 1: Foundation Core (Weeks 1-3) ────────────────────────────────────── COMPLETE
├── Week 1: Secrets, Safety, Memory
├── Week 2: Model Router, Tool Executor
└── Week 3: API Gateway, Integration

Phase 1 Addendum: Critical Gaps (Pre-Phase 3) ──────────────────────────── REQUIRED
├── MT1.1: Task Queue Architecture (Redis Streams) ──────── 2 days
├── MT1.2: Model Streaming Interface ────────────────────── 1.5 days
├── MT1.3: Database Migration Strategy (Alembic) ────────── 1 day
├── MT1.4: Async Context Propagation ────────────────────── 1.5 days
├── MT1.5: Harm Classifier Failure Modes ────────────────── 1 day
├── MT1.6: Error Handling Hierarchy ─────────────────────── 1.5 days
├── MT1.7: Observability Specifications ─────────────────── 2 days
└── MT1.8: Session Lifecycle Management ─────────────────── 1.5 days
    Total: 12 days (~2.5 weeks)

Phase 2: Cognitive Brain (Weeks 4-7) ───────────────────────────────────── REQUIRED
├── MT2.1: Identity & Principles Engine ─────────────────── 2 days
├── MT2.2: Reasoning Engine (CoT, ToT, ReAct) ───────────── 3 days
├── MT2.3: Goal Manager with Priority Queue ──────────────── 2 days
├── MT2.4: Task Decomposer with DAG ─────────────────────── 2 days
└── MT2.5: Task Scheduler with Batching ─────────────────── 2 days
    Total: 11 days (~2.5 weeks)

Phase 3: Agent Orchestration (Weeks 8-11) ────────────────────────────── CURRENT
├── Week 8: Agent Base, Registry, Manager, ResearchAgent
├── Week 9: LangGraph, State Machines, CodingAgent, PlanningAgent
├── Week 10: AgentBus, SharedWorkspace, Skills, TestingAgent, DataAgent
└── Week 11: Skill Composer, Monitor, Heartbeat, Integration
```

### 3.2 Critical Path Analysis

```
CRITICAL PATH (Must complete in sequence):

Phase 1 Addendum
├── MT1.4 Async Context Propagation ─┐
├── MT1.6 Error Handling Hierarchy ─┼──> Phase 2
└── MT1.8 Session Lifecycle Mgmt ───┘

Phase 2
├── MT2.1 Identity & Principles ────┐
├── MT2.2 Reasoning Engine ───────────┤
├── MT2.3 Goal Manager ─────────────┼──> Phase 3
├── MT2.4 Task Decomposer ───────────┤
└── MT2.5 Task Scheduler ────────────┘

Phase 3
├── F3.1 Agent Base + Registry ──────┐
├── F3.2 LangGraph State Machine ────┤
├── F3.3 Agent Collaboration ────────┼──> Multi-Agent Demo
├── F3.4 Skill System ──────────────┤
└── F3.5 Agent Monitor ─────────────┘

PARALLEL TRACKS (Can run concurrently):

Infrastructure Track:
├── MT1.1 Task Queue Architecture
├── MT1.3 Database Migration
└── MT1.7 Observability

Safety Track:
├── MT1.2 Model Streaming
└── MT1.5 Harm Classifier
```

### 3.3 Milestone Checkpoints

#### Pre-Phase 3 Gate (Before Week 8)

**Prerequisites Checklist**:
- [ ] All Phase 1 Addendum gaps resolved
- [ ] All Phase 2 features complete
- [ ] Integration tests passing
- [ ] Load tests meeting targets
- [ ] Documentation updated

**Go/No-Go Criteria**:
1. Task queue processes 1000 tasks without error
2. Reasoning engine produces valid CoT/ToT/ReAct outputs
3. Goal manager handles 50 concurrent goals
4. All critical path items complete

#### Phase 3 Milestones

**Milestone 3.1: Agent Foundation (End Week 8)**
- [ ] Agent base classes implemented
- [ ] Agent registry operational
- [ ] ResearchAgent functional
- [ ] Can create and manage agents via API

**Milestone 3.2: Orchestration (End Week 9)**
- [ ] LangGraph integrated
- [ ] State machine operational
- [ ] CodingAgent and PlanningAgent functional
- [ ] Can execute simple workflows

**Milestone 3.3: Collaboration (End Week 10)**
- [ ] AgentBus operational
- [ ] SharedWorkspace functional
- [ ] Skill system operational
- [ ] All 5 agent types functional
- [ ] Agents can collaborate

**Milestone 3.4: Production Ready (End Week 11)**
- [ ] Skill composer operational
- [ ] Monitoring operational
- [ ] Heartbeat and recovery working
- [ ] Multi-agent demo successful
- [ ] Load tests passing
- [ ] Documentation complete

### 3.4 Dependency Matrix

| Task | Depends On | Blocks |
|------|-----------|--------|
| F3.1 Agent Base | MT2.1, MT2.2 | F3.2, F3.3, F3.4, F3.5 |
| F3.2 LangGraph | F3.1, MT2.4 | F3.3, F3.5 |
| F3.3 AgentBus | F3.1, MT1.1 | F3.5 |
| F3.4 Skill System | F3.1, MT2.3 | F3.5 |
| F3.5 Monitor | F3.1, F3.2, F3.3 | Demo |
| ResearchAgent | F3.1 | Demo |
| CodingAgent | F3.1, F3.2 | Demo |
| PlanningAgent | F3.1, F3.2, MT2.4 | Demo |
| TestingAgent | F3.1, F3.4 | Demo |
| DataAgent | F3.1, F3.4 | Demo |

---

## 4. Risk Register

### 4.1 Updated Risk Assessment

| Risk | Level | Description | Mitigation | Owner |
|------|-------|-------------|------------|-------|
| **Phase 2 Incomplete** | CRITICAL | Phase 2 features not ready before Phase 3 start | Gate review at end of Phase 2; delay Phase 3 if needed | Tech Lead |
| **LangGraph Learning Curve** | HIGH | Team unfamiliar with LangGraph patterns | Allocate 2 days for learning; start with simple graphs | Architect |
| **Agent Communication Deadlocks** | HIGH | Agents waiting on each other indefinitely | Implement timeouts; circuit breaker pattern; deadlock detection | Backend Lead |
| **SharedWorkspace Concurrency** | HIGH | Race conditions in shared state | Use Redis transactions; implement vector clocks; test heavily | Backend Lead |
| **Skill Composition Complexity** | MEDIUM | Composite skills become unmaintainable | Limit composition depth to 5; validation at registration | Tech Lead |
| **Heartbeat False Positives** | MEDIUM | Network hiccups trigger unnecessary recovery | Exponential backoff for heartbeat detection; 3-strike rule | DevOps |
| **Memory Leak in Agents** | MEDIUM | Long-running agents accumulate memory | Implement memory limits; periodic restarts; profiling | Backend Lead |
| **Message Queue Overflow** | MEDIUM | AgentBus queues grow unbounded | Implement backpressure; TTL on messages; queue size limits | Backend Lead |
| **Workflow Checkpoint Bloat** | LOW | Checkpoints accumulate over time | Automatic cleanup; retention policy; compression | Architect |
| **Agent State Corruption** | LOW | Partial state updates corrupt agent | Atomic state updates; validation; recovery from last good state | Backend Lead |

### 4.2 Dependency Risks

| Dependency Risk | Impact | Mitigation |
|----------------|--------|------------|
| Redis Streams not performant | AgentBus latency increases | Fallback to in-memory queue; shard streams by session |
| LangGraph API changes | Breaking changes during development | Pin version; abstraction layer; weekly dependency check |
| PostgreSQL connection limits | Cannot scale agents | Connection pooling; read replicas; query optimization |
| Phase 1 gaps not resolved | Phase 3 blocked | Weekly gap review; parallel work streams; escalate blockers |

### 4.3 Risk Monitoring

**Weekly Risk Review**:
- Review all HIGH and CRITICAL risks
- Update risk status and mitigation effectiveness
- Escalate new risks immediately

**Risk Triggers**:
- Phase 2 completion < 80% by Week 7: Escalate to project lead
- LangGraph spike > 3 days: Consider alternative orchestration
- Agent communication test failures > 20%: Halt and redesign

---

## 5. Appendices

### Appendix A: Definition of Done

Phase 3 is complete when **all** conditions below are true:

- [ ] All 20 acceptance criteria pass in CI
- [ ] Multi-agent demo executes successfully end-to-end
- [ ] Load test: 50 concurrent agents, P99 task completion < 5s
- [ ] All 5 agent types operational with full skill access
- [ ] Agent collaboration: 5 agents complete task together
- [ ] Workflow pause/resume works correctly
- [ ] Automatic recovery from agent failure
- [ ] Test coverage >= 85% for all Phase 3 modules
- [ ] API documentation complete (OpenAPI spec)
- [ ] Runbook for common operational issues
- [ ] Monitoring dashboard operational
- [ ] Zero critical or high security vulnerabilities

### Appendix B: Resource Requirements

| Resource | Phase 3 Requirement | Notes |
|----------|---------------------|-------|
| Compute | 4 vCPU, 16GB RAM | Agent runtime |
| PostgreSQL | 100GB, 100 connections | Agent state, checkpoints |
| Redis | 8GB, cluster mode | Message bus, cache |
| Storage | 50GB SSD | Logs, checkpoints |
| Network | 100Mbps | Inter-service communication |

### Appendix C: Team Structure

| Role | Responsibility | Phase 3 Allocation |
|------|---------------|---------------------|
| Tech Lead | Architecture, unblocking | 50% |
| Backend Lead | Agent system, collaboration | 100% |
| ML Engineer | Agent behavior, skills | 100% |
| DevOps | Monitoring, deployment | 50% |
| QA Engineer | Testing, automation | 100% |

### Appendix D: Glossary

| Term | Definition |
|------|------------|
| Agent | Autonomous entity that can perceive, decide, and act |
| AgentBus | Message broker for agent-to-agent communication |
| Skill | Composable capability that agents can invoke |
| LangGraph | Library for building stateful agent workflows |
| SharedWorkspace | Distributed state store for agent collaboration |
| Orchestration | Coordination of multiple agents in a workflow |
| Heartbeat | Periodic signal indicating agent health |
| Checkpoint | Persisted state for workflow recovery |

---

*Document Version: 1.0*
*Last Updated: 2026-03-17*
*Author: Product Planning Architect Agent*
