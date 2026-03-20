# Person AI - Cognitive AI Operating System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![Phase Status](https://img.shields.io/badge/Phase-1%2F6%20Complete-orange.svg)](phase1.md)

A production-grade **Cognitive AI Operating System** that provides a secure, scalable runtime environment for LLM agents with advanced cognitive capabilities, multi-agent orchestration, and self-improvement mechanisms.

## 📋 Table of Contents

- [Project Vision](#project-vision)
- [Roadmap Overview](#roadmap-overview)
- [Architecture](#architecture)
- [Features by Phase](#features-by-phase)
- [Installation](#installation)
- [Configuration](#configuration)
- [API Documentation](#api-documentation)
- [Usage Examples](#usage-examples)
- [Development](#development)
- [Monitoring and Observability](#monitoring-and-observability)
- [Troubleshooting](#troubleshooting)
- [Additional Resources](#additional-resources)
- [License](#license)

---

## 🎯 Project Vision

### What is a Cognitive AI OS?

Person AI is a **Cognitive AI Operating System** - a comprehensive runtime environment that enables LLM agents to operate with human-like cognitive capabilities, persistent memory, autonomous decision-making, and continuous self-improvement. Unlike traditional AI assistants that respond to individual prompts, Person AI provides a complete operating system for AI agents with:

- **Persistent Identity**: Agents maintain consistent personality, principles, and knowledge across sessions
- **Autonomous Planning**: Break down complex goals into executable tasks with dependency resolution
- **Multi-Agent Collaboration**: Specialized agents work together on complex problems
- **Self-Improvement**: Agents learn from experience and optimize their own capabilities
- **Production-Grade Infrastructure**: Scalable, secure, observable, and maintainable

### Comparison to Existing Systems

| Feature                       | Person AI                               | OpenDevin | Claude Code | AutoGPT    |
| ----------------------------- | --------------------------------------- | --------- | ----------- | ---------- |
| **Multi-Agent Orchestration** | ✅ 5 specialized agents                 | ✅ Basic  | ❌          | ✅ Limited |
| **Cognitive Architecture**    | ✅ Identity + Principles + Reasoning    | ❌        | ❌          | ❌         |
| **Persistent Memory**         | ✅ 2-tier (Redis + PostgreSQL)          | ✅        | ❌          | ✅ Basic   |
| **Planning Engine**           | ✅ Goal decomposition + DAG scheduling  | ✅        | ❌          | ✅ Basic   |
| **Self-Improvement**          | ✅ Skill optimization + tool generation | ❌        | ❌          | ❌         |
| **Production Security**       | ✅ Harm classifier + circuit breaker    | ⚠️ Basic  | ✅          | ⚠️ Basic   |
| **Observability**             | ✅ OpenTelemetry + Prometheus + Grafana | ⚠️ Basic  | ✅          | ⚠️ Basic   |
| **Skill System**              | ✅ Versioned, composable workflows      | ❌        | ❌          | ❌         |
| **Git Integration**           | ✅ Full lifecycle (clone → PR)          | ✅        | ✅          | ⚠️ Basic   |
| **Browser Automation**        | ✅ Playwright headless                  | ✅        | ❌          | ✅         |
| **Vector Memory**             | ✅ Qdrant + Neo4j                       | ❌        | ❌          | ❌         |
| **Event-Driven**              | ✅ Cron + Webhook + Pub/Sub             | ⚠️ Basic  | ❌          | ❌         |

### Unique Value Proposition

Person AI stands out by combining:

1. **Cognitive Depth**: Identity, principles, and reasoning engines create agents with consistent behavior and ethical constraints
2. **Production Readiness**: Built-in security, observability, and scalability from day one
3. **Self-Improvement**: Agents continuously optimize their skills and generate new tools
4. **Multi-Agent Synergy**: Specialized agents collaborate through LangGraph workflows
5. **Knowledge Graph Integration**: Combines vector search with entity relationships for deeper understanding

---

## 🗺️ Roadmap Overview

### Phase Progression Timeline

```mermaid
gantt
    title Person AI Development Roadmap
    dateFormat  YYYY-MM-DD
    section Phase 1
    Foundation Core           :p1, 2024-01-01, 30d
    section Phase 2
    Cognitive Brain           :p2, after p1, 45d
    section Phase 3
    Agent Orchestration       :p3, after p2, 60d
    section Phase 4
    Coding Agent Environment  :p4, after p3, 45d
    section Phase 5
    Persistent Runtime        :p5, after p4, 60d
    section Phase 6
    Self-Improvement          :p6, after p5, 75d
```

### Current Phase Status

| Phase       | Name                     | Status      | Progress | Documentation          |
| ----------- | ------------------------ | ----------- | -------- | ---------------------- |
| **Phase 1** | Foundation Core          | ✅ Complete | 100%     | [phase1.md](phase1.md) |
| **Phase 2** | Cognitive Brain          | ✅ Complete | 100%     | [phase2.md](phase2.md) |
| **Phase 3** | Agent Orchestration      | ✅ Complete | 100%     | [phase3.md](phase3.md) |
| **Phase 4** | Coding Agent Environment | ✅ Complete | 100%     | [phase4.md](phase4.md) |
| **Phase 5** | Persistent Runtime       | ✅ Complete | 100%     | [phase5.md](phase5.md) |
| **Phase 6** | Self-Improvement         | ✅ Complete | 100%     | [phase6.md](phase6.md) |

### Capability Matrix

| Capability                | Phase 1 | Phase 2 | Phase 3 | Phase 4 | Phase 5 | Phase 6 |
| ------------------------- | ------- | ------- | ------- | ------- | ------- | ------- |
| **Model Routing**         | ✅      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Tool Execution**        | ✅      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Memory Stack**          | ✅      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Safety Systems**        | ✅      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Identity Engine**       | ❌      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Principles Engine**     | ❌      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Reasoning Strategies**  | ❌      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Goal Management**       | ❌      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Task Planning**         | ❌      | ✅      | ✅      | ✅      | ✅      | ✅      |
| **Multi-Agent System**    | ❌      | ❌      | ✅      | ✅      | ✅      | ✅      |
| **Skill System**          | ❌      | ❌      | ✅      | ✅      | ✅      | ✅      |
| **Agent Collaboration**   | ❌      | ❌      | ✅      | ✅      | ✅      | ✅      |
| **Code Sandbox**          | ❌      | ❌      | ❌      | ✅      | ✅      | ✅      |
| **Git Integration**       | ❌      | ❌      | ❌      | ✅      | ✅      | ✅      |
| **Browser Automation**    | ❌      | ❌      | ❌      | ✅      | ✅      | ✅      |
| **Persistent Event Loop** | ❌      | ❌      | ❌      | ❌      | ✅      | ✅      |
| **Vector Memory**         | ❌      | ❌      | ❌      | ❌      | ✅      | ✅      |
| **Knowledge Graph**       | ❌      | ❌      | ❌      | ❌      | ✅      | ✅      |
| **Distributed Queue**     | ❌      | ❌      | ❌      | ❌      | ✅      | ✅      |
| **OpenTelemetry**         | ❌      | ❌      | ❌      | ❌      | ✅      | ✅      |
| **Performance Analysis**  | ❌      | ❌      | ❌      | ❌      | ❌      | ✅      |
| **Skill Optimization**    | ❌      | ❌      | ❌      | ❌      | ❌      | ✅      |
| **Tool Generation**       | ❌      | ❌      | ❌      | ❌      | ❌      | ✅      |
| **Knowledge Updates**     | ❌      | ❌      | ❌      | ❌      | ❌      | ✅      |
| **Meta-Reflection**       | ❌      | ❌      | ❌      | ❌      | ❌      | ✅      |

---

## 🏗️ Architecture

### High-Level System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        CLI[CLI Client]
        Web[Web Dashboard]
        API[REST API]
    end

    subgraph "API Gateway"
        Gateway[FastAPI Gateway]
        Auth[Authentication]
        RateLimit[Rate Limiting]
    end

    subgraph "Cognitive Layer"
        Identity[Identity Engine]
        Principles[Principles Engine]
        Reasoning[Reasoning Engine]
        Strategies[Reasoning Strategies]
    end

    subgraph "Planning Layer"
        GoalMgr[Goal Manager]
        TaskDecomp[Task Decomposer]
        TaskSched[Task Scheduler]
        DepResolver[Dependency Resolver]
    end

    subgraph "Agent Layer"
        AgentMgr[Agent Manager]
        AgentReg[Agent Registry]
        Collaboration[Collaboration Engine]
        SkillSys[Skill System]
    end

    subgraph "Execution Layer"
        ToolExec[Tool Executor]
        CodeSandbox[Docker Sandbox]
        GitTool[Git Workflow]
        BrowserTool[Browser Control]
    end

    subgraph "Memory Layer"
        Tier1[Redis - Tier 1]
        Tier2[PostgreSQL - Tier 2]
        Vector[Qdrant - Vector]
        Graph[Neo4j - Knowledge Graph]
    end

    subgraph "Infrastructure Layer"
        Queue[Celery Queue]
        EventLoop[Event Loop]
        Tracing[OpenTelemetry]
        Metrics[Prometheus]
        Logs[Structured Logging]
    end

    subgraph "Safety Layer"
        HarmClass[Harm Classifier]
        CircuitBreaker[Circuit Breaker]
        Secrets[Secrets Vault]
    end

    subgraph "Self-Improvement"
        PerfAnalyzer[Performance Analyzer]
        SkillOpt[Skill Optimizer]
        ToolGen[Tool Generator]
        KnowledgeUpdater[Knowledge Updater]
        MetaReflect[Meta-Reflection]
    end

    CLI --> Gateway
    Web --> Gateway
    API --> Gateway

    Gateway --> Auth
    Gateway --> RateLimit
    Gateway --> Identity
    Gateway --> GoalMgr
    Gateway --> AgentMgr

    Identity --> Principles
    Identity --> Reasoning
    Reasoning --> Strategies

    GoalMgr --> TaskDecomp
    TaskDecomp --> TaskSched
    TaskSched --> DepResolver

    AgentMgr --> AgentReg
    AgentMgr --> Collaboration
    AgentMgr --> SkillSys

    TaskSched --> ToolExec
    ToolExec --> CodeSandbox
    ToolExec --> GitTool
    ToolExec --> BrowserTool

    ToolExec --> Tier1
    Tier1 --> Tier2
    Tier2 --> Vector
    Tier2 --> Graph

    TaskSched --> Queue
    Queue --> EventLoop
    EventLoop --> Tracing
    Tracing --> Metrics
    Metrics --> Logs

    Gateway --> HarmClass
    ToolExec --> CircuitBreaker
    Secrets --> ToolExec

    EventLoop --> PerfAnalyzer
    SkillSys --> SkillOpt
    ToolExec --> ToolGen
    Tier2 --> KnowledgeUpdater
    Reasoning --> MetaReflect
```

### Component Breakdown by Phase

#### Phase 1: Foundation Core

- **Multi-Model Router** ([`ai_os/models/router.py`](ai_os/models/router.py)): Route tasks to optimal LLM with fallback
- **Tool Executor Engine** ([`ai_os/tools/executor.py`](ai_os/tools/executor.py)): Sandboxed, permission-gated execution
- **Memory Stack** ([`ai_os/memory/`](ai_os/memory/)): Two-tier persistent memory (Redis + PostgreSQL)
- **Harm Classifier** ([`ai_os/safety/harm_classifier.py`](ai_os/safety/harm_classifier.py)): Runtime safety gate
- **API Gateway** ([`ai_os/api/gateway.py`](ai_os/api/gateway.py)): FastAPI with rate limiting and streaming
- **Secrets Vault Integration** ([`ai_os/secrets/client.py`](ai_os/secrets/client.py)): HashiCorp Vault client

#### Phase 2: Cognitive Brain

- **Identity Engine** ([`ai_os/cognitive/identity_engine.py`](ai_os/cognitive/identity_engine.py)): System persona management
- **Principles Engine** ([`ai_os/cognitive/principles_engine.py`](ai_os/cognitive/principles_engine.py)): Constraint enforcement
- **Reasoning Engine** ([`ai_os/cognitive/reasoning_engine.py`](ai_os/cognitive/reasoning_engine.py)): CoT, ToT, ReAct strategies
- **Goal Manager** ([`ai_os/planning/goal_manager.py`](ai_os/planning/goal_manager.py)): Priority queue with conflict resolution
- **Task Decomposer** ([`ai_os/planning/task_decomposer.py`](ai_os/planning/task_decomposer.py)): Break goals into DAGs
- **Task Scheduler** ([`ai_os/planning/task_scheduler.py`](ai_os/planning/task_scheduler.py)): Schedule execution with dependencies

#### Phase 3: Agent Orchestration

- **Agent Manager** ([`ai_os/api/routes/`](ai_os/api/routes/)): Agent lifecycle management
- **LangGraph Orchestration**: State machine workflows
- **Collaboration Engine**: Multi-agent coordination
- **Skill System**: Versioned, composable workflows
- **Agent Monitor**: Heartbeat and health checks

#### Phase 4: Coding Agent Environment

- **Docker Sandbox**: Isolated code execution
- **Terminal Tool**: Shell command execution
- **Filesystem Tool**: File operations
- **Git Workflow Tool**: Full git lifecycle
- **Browser Control Tool**: Playwright automation
- **Test Runner**: Code quality and testing

#### Phase 5: Persistent Runtime

- **Persistent Event Loop**: Continuously running process
- **Distributed Task Queue**: Celery + Redis
- **Vector Memory**: Qdrant for semantic search
- **Knowledge Graph**: Neo4j for entity relationships
- **OpenTelemetry Tracing**: Distributed tracing
- **Structured Logging**: Debug console

#### Phase 6: Self-Improvement

- **Performance Analyzer**: Failure attribution
- **Skill Optimizer**: Few-shot distillation with DSPy
- **Tool Generator**: Runtime tool creation
- **Knowledge Updater**: Learning consolidation
- **Meta-Reflection Module**: Self-awareness

### Data Flow

```mermaid
sequenceDiagram
    participant Client
    participant Gateway
    participant Identity
    participant Reasoning
    participant Planning
    participant Agent
    participant Tools
    participant Memory
    participant Safety

    Client->>Gateway: Submit Goal
    Gateway->>Identity: Load Identity
    Identity->>Principles: Apply Constraints
    Gateway->>Safety: Check Harm
    Safety-->>Gateway: Safe to proceed

    Gateway->>Planning: Create Goal
    Planning->>TaskDecomp: Decompose into Tasks
    TaskDecomp->>DepResolver: Resolve Dependencies
    Planning->>TaskSched: Schedule Tasks

    TaskSched->>Agent: Assign Task
    Agent->>Reasoning: Select Strategy
    Reasoning->>Agent: Execution Plan

    Agent->>Tools: Execute Tool
    Tools->>Safety: Check Safety
    Safety-->>Tools: Approved
    Tools->>Memory: Store Result
    Memory-->>Agent: Retrieved

    Agent->>Planning: Update Status
    Planning->>Gateway: Progress Update
    Gateway->>Client: SSE Event

    Agent->>Reasoning: Reflect on Result
    Reasoning->>Planning: Adjust Plan
```

### Technology Stack

| Category               | Technology                | Purpose                        |
| ---------------------- | ------------------------- | ------------------------------ |
| **API Framework**      | FastAPI 0.104+            | REST API with async support    |
| **LLM Providers**      | Anthropic, OpenAI, Ollama | Model routing and inference    |
| **Memory**             | Redis 7+, PostgreSQL 16   | Tiered persistent storage      |
| **Vector Search**      | Qdrant                    | Semantic memory retrieval      |
| **Knowledge Graph**    | Neo4j                     | Entity relationship storage    |
| **Task Queue**         | Celery + Redis            | Distributed task execution     |
| **Orchestration**      | LangGraph                 | Multi-agent workflows          |
| **Code Execution**     | Docker                    | Sandboxed execution            |
| **Browser Automation** | Playwright                | Headless browser control       |
| **Git Integration**    | GitPython                 | Version control operations     |
| **Tracing**            | OpenTelemetry             | Distributed tracing            |
| **Metrics**            | Prometheus                | Performance metrics            |
| **Logging**            | structlog                 | Structured logging             |
| **Secrets**            | HashiCorp Vault           | Secure secrets management      |
| **Rate Limiting**      | slowapi                   | API rate limiting              |
| **Testing**            | pytest, pytest-cov        | Unit and integration tests     |
| **Code Quality**       | ruff, mypy                | Linting and type checking      |
| **Self-Improvement**   | DSPy                      | Few-shot learning optimization |

---

## ✨ Features by Phase

### Phase 1: Foundation Core

**Status**: ✅ Complete | **Documentation**: [phase1.md](phase1.md)

Phase 1 establishes the foundational infrastructure for the Cognitive AI OS, providing secure, scalable core capabilities.

#### 1.1 Multi-Model Router

- **File**: [`ai_os/models/router.py`](ai_os/models/router.py)
- **Capabilities**:
  - Route tasks to optimal LLM (Anthropic, OpenAI, Ollama)
  - Automatic fallback on failure
  - Streaming response support
  - Cost optimization based on task complexity
  - Model selection based on task type

#### 1.2 Tool Executor Engine

- **File**: [`ai_os/tools/executor.py`](ai_os/tools/executor.py)
- **Capabilities**:
  - Sandboxed execution environment
  - Permission-gated tool access
  - Support for bash, file, and Python tools
  - Resource limits and timeouts
  - Execution result caching

#### 1.3 Memory Stack

- **Files**: [`ai_os/memory/stack.py`](ai_os/memory/stack.py), [`ai_os/memory/tier1.py`](ai_os/memory/tier1.py), [`ai_os/memory/tier2.py`](ai_os/memory/tier2.py)
- **Capabilities**:
  - Two-tier persistent memory (Redis Tier 1 + PostgreSQL Tier 2)
  - Automatic promotion from Tier 1 to Tier 2
  - Memory retrieval with relevance scoring
  - Context window management
  - Memory consolidation and cleanup

#### 1.4 Harm Classifier

- **File**: [`ai_os/safety/harm_classifier.py`](ai_os/safety/harm_classifier.py)
- **Capabilities**:
  - Runtime safety gate with rule engine
  - Heuristic scoring for potential harm
  - Circuit breaker for repeated violations
  - Configurable safety thresholds
  - Audit logging for safety events

#### 1.5 API Gateway

- **File**: [`ai_os/api/gateway.py`](ai_os/api/gateway.py)
- **Capabilities**:
  - FastAPI with async support
  - Rate limiting with slowapi
  - Streaming responses via SSE
  - Request/response validation
  - CORS and security headers

#### 1.6 Secrets Vault Integration

- **File**: [`ai_os/secrets/client.py`](ai_os/secrets/client.py)
- **Capabilities**:
  - HashiCorp Vault client
  - Secure secret retrieval
  - Secret rotation support
  - Cached secret access
  - Audit logging for secret access

---

### Phase 2: Cognitive Brain

**Status**: ✅ Complete | **Documentation**: [phase2.md](phase2.md)

Phase 2 adds cognitive capabilities, enabling agents to reason, plan, and maintain consistent identity and principles.

#### 2.1 Identity & Principles Engine

- **Files**: [`ai_os/cognitive/identity_engine.py`](ai_os/cognitive/identity_engine.py), [`ai_os/cognitive/principles_engine.py`](ai_os/cognitive/principles_engine.py)
- **Configuration**: [`ai_os/config/identity.yaml`](ai_os/config/identity.yaml), [`ai_os/config/principles.yaml`](ai_os/config/principles.yaml)
- **Capabilities**:
  - System persona management with configurable identity
  - Principle-based constraint enforcement
  - Context-aware behavior adaptation
  - Ethical decision-making framework
  - Personality consistency across sessions

#### 2.2 Reasoning Engine

- **File**: [`ai_os/cognitive/reasoning_engine.py`](ai_os/cognitive/reasoning_engine.py)
- **Strategies**: [`ai_os/cognitive/strategies/`](ai_os/cognitive/strategies/)
- **Capabilities**:
  - Chain-of-Thought (CoT) reasoning
  - Tree-of-Thought (ToT) exploration
  - ReAct (Reason + Act) strategy
  - Strategy selection based on task complexity
  - Reasoning trace logging

#### 2.3 Goal Manager

- **File**: [`ai_os/planning/goal_manager.py`](ai_os/planning/goal_manager.py)
- **API**: [`ai_os/api/routes/goals.py`](ai_os/api/routes/goals.py)
- **Capabilities**:
  - Priority queue for goal management
  - Conflict resolution for competing goals
  - Goal lifecycle tracking (pending, active, completed, failed)
  - Goal dependency management
  - Real-time goal status updates via SSE

#### 2.4 Task Decomposer

- **File**: [`ai_os/planning/task_decomposer.py`](ai_os/planning/task_decomposer.py)
- **Capabilities**:
  - Break complex goals into executable tasks
  - Generate task DAGs (Directed Acyclic Graphs)
  - Identify task dependencies
  - Estimate task complexity and duration
  - Handle task decomposition failures

#### 2.5 Task Scheduler

- **File**: [`ai_os/planning/task_scheduler.py`](ai_os/planning/task_scheduler.py)
- **Capabilities**:
  - Schedule tasks based on dependencies
  - Parallel execution of independent tasks
  - Resource-aware scheduling
  - Task retry and backoff strategies
  - Schedule optimization

---

### Phase 3: Agent Orchestration

**Status**: ✅ Complete | **Documentation**: [phase3.md](phase3.md)

Phase 3 introduces multi-agent orchestration, enabling specialized agents to collaborate on complex tasks.

#### 3.1 Agent Manager & Registry

- **Files**: [`ai_os/api/routes/`](ai_os/api/routes/)
- **Capabilities**:
  - Agent lifecycle management (create, start, stop, terminate)
  - Agent registry with metadata
  - Agent health monitoring
  - Agent capability discovery
  - Agent pool management

#### 3.2 LangGraph State Machine Orchestration

- **Capabilities**:
  - State machine-based agent workflows
  - Checkpoint-based state persistence
  - State transitions with guards
  - Parallel state execution
  - State visualization and debugging

#### 3.3 Agent Collaboration Engine

- **Capabilities**:
  - Multi-agent task coordination
  - Agent-to-agent communication
  - Shared context management
  - Conflict resolution between agents
  - Collaborative decision-making

#### 3.4 Skill System

- **Capabilities**:
  - Versioned skill definitions
  - Composable skill workflows
  - Skill discovery and invocation
  - Skill performance tracking
  - Skill dependency management

#### 3.5 Agent Monitor & Heartbeat

- **Capabilities**:
  - Real-time agent health monitoring
  - Heartbeat mechanism for liveness
  - Agent performance metrics
  - Anomaly detection
  - Automatic recovery from failures

#### Agent Types

| Agent Type        | Specialization                     | Key Skills                                   |
| ----------------- | ---------------------------------- | -------------------------------------------- |
| **ResearchAgent** | Information gathering and analysis | Web search, document analysis, summarization |
| **CodingAgent**   | Software development and debugging | Code generation, testing, debugging          |
| **PlanningAgent** | Task planning and coordination     | Goal decomposition, dependency resolution    |
| **TestingAgent**  | Quality assurance and validation   | Test generation, execution, reporting        |
| **DataAgent**     | Data processing and analysis       | ETL, visualization, statistical analysis     |

---

### Phase 4: Coding Agent Environment

**Status**: ✅ Complete | **Documentation**: [phase4.md](phase4.md)

Phase 4 provides a secure, isolated environment for coding agents to execute code, manage git repositories, and automate browser interactions.

#### 4.1 Secure Code Execution Sandbox

- **Capabilities**:
  - Docker-based isolated execution
  - Resource limits (CPU, memory, disk)
  - Network isolation
  - Filesystem sandboxing
  - Execution timeout enforcement

#### 4.2 Terminal Tool

- **Capabilities**:
  - Shell command execution
  - Command history and replay
  - Output capture and streaming
  - Error handling and reporting
  - Interactive command support

#### 4.3 Filesystem Tool

- **Capabilities**:
  - File read/write operations
  - Directory traversal and management
  - File permissions handling
  - Symbolic link support
  - File content diffing

#### 4.4 Git Workflow Tool

- **Capabilities**:
  - Full git lifecycle (clone, commit, push, pull)
  - Branch management
  - Merge and conflict resolution
  - Pull request creation
  - Git history analysis

#### 4.5 Browser Control Tool

- **Capabilities**:
  - Playwright headless browser automation
  - Page navigation and interaction
  - Element selection and manipulation
  - Screenshot capture
  - Network request interception

#### 4.6 Test Runner & Code Quality

- **Capabilities**:
  - Automated test execution
  - Code coverage reporting
  - Linting and formatting
  - Static analysis
  - Code quality metrics

---

### Phase 5: Persistent Runtime

**Status**: ✅ Complete | **Documentation**: [phase5.md](phase5.md)

Phase 5 enables persistent, event-driven operation with advanced memory and observability capabilities.

#### 5.1 Persistent Event Loop

- **Capabilities**:
  - Continuously running process
  - Cron-based scheduled tasks
  - Webhook event handling
  - Pub/Sub message processing
  - Event-driven goal activation

#### 5.2 Distributed Task Queue

- **Capabilities**:
  - Celery-based task distribution
  - Redis-backed message broker
  - Worker pool management
  - Task result storage
  - Task priority and routing

#### 5.3 Vector Memory & Knowledge Graph

- **Capabilities**:
  - Qdrant for semantic search
  - Neo4j for entity relationships
  - Hybrid retrieval (vector + graph)
  - Knowledge graph traversal
  - Entity extraction and linking

#### 5.4 OpenTelemetry Tracing

- **Capabilities**:
  - Distributed tracing across services
  - Span propagation
  - Trace context management
  - Performance profiling
  - Jaeger integration

#### 5.5 Structured Logging & Debug Console

- **Capabilities**:
  - Structured JSON logging
  - Log level filtering
  - Log aggregation
  - Debug console for real-time monitoring
  - Log search and analysis

---

### Phase 6: Self-Improvement

**Status**: ✅ Complete | **Documentation**: [phase6.md](phase6.md)

Phase 6 enables agents to learn from experience, optimize their capabilities, and generate new tools autonomously.

#### 6.1 Performance Analyzer

- **Capabilities**:
  - Failure attribution analysis
  - Success pattern identification
  - Performance bottleneck detection
  - Root cause analysis
  - Improvement recommendations

#### 6.2 Skill Optimizer

- **Capabilities**:
  - Few-shot distillation with DSPy
  - Skill performance optimization
  - Example selection and refinement
  - Prompt engineering automation
  - A/B testing for skill variants

#### 6.3 Tool Generator

- **Capabilities**:
  - Runtime tool creation
  - Tool specification generation
  - Tool implementation synthesis
  - Tool testing and validation
  - Tool registration and discovery

#### 6.4 Knowledge Updater

- **Capabilities**:
  - Learning consolidation
  - Knowledge graph updates
  - Memory reorganization
  - Outdated knowledge pruning
  - Knowledge quality scoring

#### 6.5 Self-Reflection Module

- **Capabilities**:
  - Meta-cognitive awareness
  - Self-assessment and critique
  - Goal alignment verification
  - Principle compliance checking
  - Continuous improvement loop

---

## 🚀 Installation

### Prerequisites

- **Python**: 3.11 or higher
- **Docker**: 20.10+ (for code sandbox)
- **Redis**: 7.0+ (for Tier 1 memory and task queue)
- **PostgreSQL**: 16+ (for Tier 2 memory)
- **Qdrant**: 1.7+ (for vector memory)
- **Neo4j**: 5.0+ (for knowledge graph)
- **HashiCorp Vault**: 1.15+ (for secrets management, optional)

### Quick Start

#### 1. Clone the Repository

```bash
git clone https://github.com/your-org/person-ai.git
cd person-ai
```

#### 2. Install Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

#### 3. Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit .env with your settings
# Required: ANTHROPIC_API_KEY or OPENAI_API_KEY
# Optional: OLLAMA_BASE_URL, VAULT_ADDR, etc.
```

#### 4. Initialize Database

```bash
# Run database migrations
alembic upgrade head

# Initialize vector database
python -m ai_os.tools.init_vector_db
```

#### 5. Start Services

```bash
# Using Docker Compose (recommended)
docker-compose up -d

# Or start individual services
redis-server
postgres -D /usr/local/var/postgres
qdrant
neo4j start
```

#### 6. Run the API

```bash
# Development server
uvicorn ai_os.api.main:app --reload --host 0.0.0.0 --port 8000

# Production server
gunicorn ai_os.api.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

#### 7. Verify Installation

```bash
# Health check
curl http://localhost:8000/health

# API documentation
open http://localhost:8000/docs
```

### Development Setup

#### 1. Install Development Dependencies

```bash
pip install -e ".[dev]"
```

#### 2. Configure Development Environment

```bash
# Enable debug mode
export DEBUG=true
export LOG_LEVEL=debug

# Enable test database
export DATABASE_URL=postgresql://user:pass@localhost/person_ai_test
```

#### 3. Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=ai_os --cov-report=html

# Run specific test suite
pytest tests/unit/
pytest tests/integration/
pytest tests/acceptance/
```

#### 4. Code Quality Checks

```bash
# Linting
ruff check ai_os/

# Type checking
mypy ai_os/

# Format code
ruff format ai_os/
```

### Production Deployment

#### Docker Deployment

```bash
# Build production image
docker build -t person-ai:latest .

# Run with Docker Compose
docker-compose -f docker-compose.prod.yml up -d
```

#### Kubernetes Deployment

```bash
# Apply Kubernetes manifests
kubectl apply -f k8s/

# Check deployment status
kubectl get pods -n person-ai
```

#### Environment Variables

See [Configuration](#configuration) for required and optional environment variables.

---

## ⚙️ Configuration

### Environment Variables

#### Required Variables

| Variable            | Description                  | Example                                      |
| ------------------- | ---------------------------- | -------------------------------------------- |
| `ANTHROPIC_API_KEY` | Anthropic API key            | `sk-ant-...`                                 |
| `OPENAI_API_KEY`    | OpenAI API key               | `sk-...`                                     |
| `DATABASE_URL`      | PostgreSQL connection string | `postgresql://user:pass@localhost/person_ai` |
| `REDIS_URL`         | Redis connection string      | `redis://localhost:6379/0`                   |
| `QDRANT_URL`        | Qdrant connection string     | `http://localhost:6333`                      |
| `NEO4J_URI`         | Neo4j connection URI         | `bolt://localhost:7687`                      |
| `NEO4J_USER`        | Neo4j username               | `neo4j`                                      |
| `NEO4J_PASSWORD`    | Neo4j password               | `password`                                   |

#### Optional Variables

| Variable                    | Description                | Default                  |
| --------------------------- | -------------------------- | ------------------------ |
| `OLLAMA_BASE_URL`           | Ollama base URL            | `http://localhost:11434` |
| `VAULT_ADDR`                | HashiCorp Vault address    | `http://localhost:8200`  |
| `VAULT_TOKEN`               | Vault authentication token | -                        |
| `LOG_LEVEL`                 | Logging level              | `INFO`                   |
| `DEBUG`                     | Debug mode                 | `false`                  |
| `MAX_MEMORY_TIER1`          | Tier 1 memory size         | `1000`                   |
| `MAX_MEMORY_TIER2`          | Tier 2 memory size         | `10000`                  |
| `RATE_LIMIT_PER_MINUTE`     | API rate limit             | `60`                     |
| `CIRCUIT_BREAKER_THRESHOLD` | Failure threshold          | `5`                      |
| `CIRCUIT_BREAKER_TIMEOUT`   | Recovery timeout (s)       | `60`                     |

### Identity Configuration

Configure the system identity in [`ai_os/config/identity.yaml`](ai_os/config/identity.yaml):

```yaml
name: "Person AI"
version: "1.0.0"
description: "A cognitive AI operating system"

personality:
  traits:
    - "helpful"
    - "curious"
    - "analytical"
    - "ethical"

  communication_style:
    tone: "professional"
    formality: "semi-formal"
    verbosity: "balanced"

  capabilities:
    - "reasoning"
    - "planning"
    - "coding"
    - "research"
    - "collaboration"

preferences:
  response_format: "structured"
  language: "english"
  timezone: "UTC"
```

### Principles Configuration

Configure system principles in [`ai_os/config/principles.yaml`](ai_os/config/principles.yaml):

```yaml
core_principles:
  - name: "safety_first"
    description: "Always prioritize safety in actions and decisions"
    priority: 1
    enforcement: "strict"

  - name: "transparency"
    description: "Be transparent about reasoning and limitations"
    priority: 2
    enforcement: "moderate"

  - name: "helpfulness"
    description: "Strive to be helpful and constructive"
    priority: 3
    enforcement: "moderate"

ethical_guidelines:
  - "Do not generate harmful content"
  - "Respect user privacy and confidentiality"
  - "Avoid bias and discrimination"
  - "Provide accurate and truthful information"

operational_constraints:
  max_execution_time: 300
  max_memory_usage: "4GB"
  allowed_domains:
    - "github.com"
    - "stackoverflow.com"
    - "pypi.org"
```

### Agent Configuration

Configure agent types and capabilities:

```yaml
agents:
  research_agent:
    type: "ResearchAgent"
    capabilities:
      - "web_search"
      - "document_analysis"
      - "summarization"
    max_concurrent_tasks: 5
    timeout: 300

  coding_agent:
    type: "CodingAgent"
    capabilities:
      - "code_generation"
      - "testing"
      - "debugging"
    max_concurrent_tasks: 3
    timeout: 600
```

### Skill System Setup

Define custom skills in the skill registry:

```yaml
skills:
  - name: "data_analysis"
    version: "1.0.0"
    description: "Analyze datasets and generate insights"
    agent_types: ["DataAgent", "ResearchAgent"]
    parameters:
      - name: "dataset_path"
        type: "string"
        required: true
      - name: "analysis_type"
        type: "enum"
        options: ["descriptive", "inferential", "predictive"]
        required: true
```

### Secrets Management

#### Using HashiCorp Vault

```bash
# Enable Vault integration
export VAULT_ADDR="http://localhost:8200"
export VAULT_TOKEN="your-vault-token"

# Store secrets
vault kv put secret/person-ai anthropic_api_key="sk-ant-..."
vault kv put secret/person-ai openai_api_key="sk-..."

# Retrieve secrets (automatic via SecretsClient)
```

#### Using Environment Variables (Development)

```bash
# Set secrets in .env file
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env
echo "OPENAI_API_KEY=sk-..." >> .env
```

---

## 📚 API Documentation

### Authentication

All API endpoints require authentication via API key or JWT token.

#### API Key Authentication

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/api/v1/goals
```

#### JWT Token Authentication

```bash
# Login to get token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'

# Use token in requests
curl -H "Authorization: Bearer your-jwt-token" http://localhost:8000/api/v1/goals
```

### Core Endpoints

#### Health Check

```http
GET /health
```

**Response**:

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "components": {
    "database": "healthy",
    "redis": "healthy",
    "qdrant": "healthy",
    "neo4j": "healthy"
  }
}
```

#### API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Goal Management

#### Create Goal

```http
POST /api/v1/goals
```

**Request Body**:

```json
{
  "title": "Build a web scraper",
  "description": "Create a web scraper to extract data from example.com",
  "priority": "high",
  "deadline": "2024-12-31T23:59:59Z",
  "tags": ["coding", "web-scraping"]
}
```

**Response**:

```json
{
  "id": "goal_123",
  "title": "Build a web scraper",
  "status": "pending",
  "priority": "high",
  "created_at": "2024-01-15T10:00:00Z"
}
```

#### List Goals

```http
GET /api/v1/goals?status=active&priority=high
```

**Response**:

```json
{
  "goals": [
    {
      "id": "goal_123",
      "title": "Build a web scraper",
      "status": "active",
      "priority": "high"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20
}
```

#### Get Goal Details

```http
GET /api/v1/goals/{goal_id}
```

#### Update Goal

```http
PATCH /api/v1/goals/{goal_id}
```

**Request Body**:

```json
{
  "status": "completed",
  "progress": 100
}
```

#### Delete Goal

```http
DELETE /api/v1/goals/{goal_id}
```

### Planning

#### Create Plan

```http
POST /api/v1/plans
```

**Request Body**:

```json
{
  "goal_id": "goal_123",
  "strategy": "tree_of_thoughts",
  "max_depth": 3
}
```

**Response**:

```json
{
  "id": "plan_456",
  "goal_id": "goal_123",
  "tasks": [
    {
      "id": "task_1",
      "title": "Research scraping libraries",
      "status": "pending",
      "dependencies": []
    },
    {
      "id": "task_2",
      "title": "Implement scraper",
      "status": "pending",
      "dependencies": ["task_1"]
    }
  ]
}
```

#### Get Plan Details

```http
GET /api/v1/plans/{plan_id}
```

#### Execute Plan

```http
POST /api/v1/plans/{plan_id}/execute
```

### Agent Management

#### List Agents

```http
GET /api/v1/agents
```

**Response**:

```json
{
  "agents": [
    {
      "id": "agent_1",
      "type": "ResearchAgent",
      "status": "idle",
      "capabilities": ["web_search", "document_analysis"]
    },
    {
      "id": "agent_2",
      "type": "CodingAgent",
      "status": "busy",
      "capabilities": ["code_generation", "testing"]
    }
  ]
}
```

#### Create Agent

```http
POST /api/v1/agents
```

**Request Body**:

```json
{
  "type": "CodingAgent",
  "configuration": {
    "max_concurrent_tasks": 3,
    "timeout": 600
  }
}
```

#### Get Agent Details

```http
GET /api/v1/agents/{agent_id}
```

#### Start Agent

```http
POST /api/v1/agents/{agent_id}/start
```

#### Stop Agent

```http
POST /api/v1/agents/{agent_id}/stop
```

#### Terminate Agent

```http
DELETE /api/v1/agents/{agent_id}
```

### Skill Invocation

#### List Skills

```http
GET /api/v1/skills
```

#### Invoke Skill

```http
POST /api/v1/skills/{skill_name}/invoke
```

**Request Body**:

```json
{
  "agent_id": "agent_1",
  "parameters": {
    "dataset_path": "/data/sales.csv",
    "analysis_type": "descriptive"
  }
}
```

### Monitoring

#### Get Metrics

```http
GET /api/v1/metrics
```

**Response**:

```json
{
  "goals": {
    "total": 100,
    "active": 25,
    "completed": 70,
    "failed": 5
  },
  "agents": {
    "total": 10,
    "active": 8,
    "idle": 2
  },
  "tasks": {
    "total": 500,
    "pending": 50,
    "running": 20,
    "completed": 420,
    "failed": 10
  }
}
```

#### Get Agent Performance

```http
GET /api/v1/agents/{agent_id}/performance
```

### SSE Event Types

Subscribe to Server-Sent Events for real-time updates:

```javascript
const eventSource = new EventSource("http://localhost:8000/api/v1/events");

eventSource.addEventListener("goal_created", (event) => {
  const data = JSON.parse(event.data);
  console.log("New goal:", data);
});

eventSource.addEventListener("task_completed", (event) => {
  const data = JSON.parse(event.data);
  console.log("Task completed:", data);
});

eventSource.addEventListener("agent_status_changed", (event) => {
  const data = JSON.parse(event.data);
  console.log("Agent status:", data);
});
```

**Event Types**:

- `goal_created`: New goal created
- `goal_updated`: Goal status updated
- `goal_completed`: Goal completed
- `goal_failed`: Goal failed
- `task_created`: New task created
- `task_started`: Task started
- `task_completed`: Task completed
- `task_failed`: Task failed
- `agent_started`: Agent started
- `agent_stopped`: Agent stopped
- `agent_status_changed`: Agent status changed
- `skill_invoked`: Skill invoked
- `skill_completed`: Skill completed
- `error`: Error occurred

---

## 💡 Usage Examples

### Basic Task Execution

```python
from ai_os.api.client import PersonAIClient

# Initialize client
client = PersonAIClient(api_key="your-api-key")

# Create a goal
goal = client.create_goal(
    title="Analyze sales data",
    description="Generate insights from Q4 sales data",
    priority="high"
)

# Execute goal
result = client.execute_goal(goal.id)
print(f"Result: {result}")
```

### Multi-Agent Collaboration

```python
from ai_os.api.client import PersonAIClient

client = PersonAIClient(api_key="your-api-key")

# Create a complex goal requiring multiple agents
goal = client.create_goal(
    title="Build and test a web application",
    description="Create a Flask app with unit tests",
    priority="high"
)

# The system automatically:
# 1. Decomposes goal into tasks
# 2. Assigns tasks to appropriate agents
# 3. Coordinates agent collaboration
# 4. Monitors progress
# 5. Aggregates results

# Monitor progress
for event in client.stream_events(goal.id):
    print(f"{event.type}: {event.data}")
```

### Complex Workflow

```python
from ai_os.api.client import PersonAIClient

client = PersonAIClient(api_key="your-api-key")

# Create a research goal
research_goal = client.create_goal(
    title="Research machine learning frameworks",
    description="Compare TensorFlow, PyTorch, and JAX",
    priority="medium"
)

# Execute research
research_result = client.execute_goal(research_goal.id)

# Create a coding goal based on research
coding_goal = client.create_goal(
    title="Implement ML model comparison",
    description=f"Based on research: {research_result.summary}",
    priority="high"
)

# Execute coding
coding_result = client.execute_goal(coding_goal.id)

# Create a testing goal
testing_goal = client.create_goal(
    title="Test ML model comparison",
    description="Ensure all models work correctly",
    priority="high"
)

# Execute testing
testing_result = client.execute_goal(testing_goal.id)
```

### Custom Skill Creation

```python
from ai_os.skills import Skill, SkillParameter

# Define custom skill
class DataVisualizationSkill(Skill):
    name = "data_visualization"
    version = "1.0.0"
    description = "Create visualizations from data"

    parameters = [
        SkillParameter("data_path", "string", required=True),
        SkillParameter("chart_type", "enum", options=["bar", "line", "scatter"], required=True),
        SkillParameter("output_path", "string", required=False)
    ]

    def execute(self, context):
        import pandas as pd
        import matplotlib.pyplot as plt

        # Load data
        data = pd.read_csv(self.parameters["data_path"])

        # Create visualization
        if self.parameters["chart_type"] == "bar":
            data.plot(kind="bar")
        elif self.parameters["chart_type"] == "line":
            data.plot(kind="line")
        elif self.parameters["chart_type"] == "scatter":
            data.plot(kind="scatter")

        # Save or return
        if "output_path" in self.parameters:
            plt.savefig(self.parameters["output_path"])
            return {"status": "success", "output": self.parameters["output_path"]}
        else:
            return {"status": "success", "plot": plt.gcf()}

# Register skill
from ai_os.skills.registry import SkillRegistry
registry = SkillRegistry()
registry.register(DataVisualizationSkill())
```

### Goal Submission with SSE

```python
import requests
import json

# Submit goal
response = requests.post(
    "http://localhost:8000/api/v1/goals",
    headers={"X-API-Key": "your-api-key"},
    json={
        "title": "Analyze customer feedback",
        "description": "Extract insights from customer reviews",
        "priority": "high"
    }
)

goal = response.json()
goal_id = goal["id"]

# Subscribe to events
events = requests.get(
    f"http://localhost:8000/api/v1/events?goal_id={goal_id}",
    stream=True,
    headers={"X-API-Key": "your-api-key"}
)

for line in events.iter_lines():
    if line:
        event = json.loads(line.decode("utf-8"))
        print(f"Event: {event['type']}")
        print(f"Data: {event['data']}")
```

---

## 🛠️ Development

### Project Structure

```
person-ai/
├── ai_os/                      # Main package
│   ├── api/                    # API layer
│   │   ├── gateway.py          # API gateway
│   │   ├── main.py             # FastAPI application
│   │   └── routes/             # API routes
│   │       ├── goals.py        # Goal management
│   │       ├── plans.py        # Planning endpoints
│   │       ├── reasoning.py    # Reasoning endpoints
│   │       └── schedule.py     # Scheduling endpoints
│   ├── cognitive/              # Cognitive layer
│   │   ├── identity_engine.py  # Identity management
│   │   ├── principles_engine.py # Principles enforcement
│   │   ├── reasoning_engine.py # Reasoning strategies
│   │   └── strategies/         # Reasoning strategy implementations
│   ├── planning/               # Planning layer
│   │   ├── goal_manager.py     # Goal management
│   │   ├── task_decomposer.py  # Task decomposition
│   │   ├── task_scheduler.py   # Task scheduling
│   │   └── dependency_resolver.py # Dependency resolution
│   ├── memory/                 # Memory layer
│   │   ├── stack.py            # Memory stack
│   │   ├── tier1.py            # Redis memory
│   │   └── tier2.py            # PostgreSQL memory
│   ├── models/                 # Model layer
│   │   └── router.py           # Multi-model router
│   ├── tools/                  # Tool layer
│   │   └── executor.py         # Tool executor
│   ├── safety/                 # Safety layer
│   │   ├── harm_classifier.py  # Harm classification
│   │   └── circuit_breaker.py  # Circuit breaker
│   ├── secrets/                # Secrets layer
│   │   └── client.py           # Vault client
│   ├── observability/          # Observability layer
│   │   ├── logging.py          # Structured logging
│   │   └── metrics.py          # Metrics collection
│   ├── config/                 # Configuration
│   │   ├── identity.yaml       # Identity configuration
│   │   └── principles.yaml     # Principles configuration
│   └── prompts/                # Prompt templates
│       ├── system.yaml         # System prompts
│       ├── tool_use.yaml       # Tool use prompts
│       ├── planning/           # Planning prompts
│       └── reasoning/          # Reasoning prompts
├── tests/                      # Test suite
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   └── acceptance/             # Acceptance tests
├── alembic/                    # Database migrations
├── docs/                       # Documentation
├── phase1.md                   # Phase 1 documentation
├── phase2.md                   # Phase 2 documentation
├── phase3.md                   # Phase 3 documentation
├── phase4.md                   # Phase 4 documentation
├── phase5.md                   # Phase 5 documentation
├── phase6.md                   # Phase 6 documentation
├── pyproject.toml              # Project configuration
├── Dockerfile                  # Docker image
├── docker-compose.yml          # Docker Compose
└── README.md                   # This file
```

### Testing Strategy

#### Unit Tests

Test individual components in isolation:

```bash
# Run unit tests
pytest tests/unit/ -v

# Run with coverage
pytest tests/unit/ --cov=ai_os --cov-report=html
```

#### Integration Tests

Test component interactions:

```bash
# Run integration tests
pytest tests/integration/ -v

# Test specific integration
pytest tests/integration/test_api.py -v
pytest tests/integration/test_cognitive_flow.py -v
pytest tests/integration/test_memory_stack.py -v
```

#### Acceptance Tests

Test end-to-end scenarios:

```bash
# Run acceptance tests
pytest tests/acceptance/ -v

# Test phase criteria
pytest tests/acceptance/test_phase2_criteria.py -v
```

### Code Quality Tools

#### Linting

```bash
# Check code style
ruff check ai_os/

# Auto-fix issues
ruff check --fix ai_os/
```

#### Type Checking

```bash
# Type check code
mypy ai_os/
```

#### Formatting

```bash
# Format code
ruff format ai_os/
```

#### Security Scanning

```bash
# Scan for security issues
bandit -r ai_os/
```

### Contribution Guidelines

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/my-feature`
3. **Make your changes**
4. **Run tests**: `pytest`
5. **Run code quality checks**: `ruff check ai_os/ && mypy ai_os/`
6. **Commit your changes**: `git commit -m "Add my feature"`
7. **Push to branch**: `git push origin feature/my-feature`
8. **Create a Pull Request**

#### Commit Message Format

Follow conventional commits:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes
- `refactor`: Code refactoring
- `test`: Test changes
- `chore`: Maintenance tasks

Example:

```
feat(planning): add task dependency resolution

Implement dependency resolver to handle task dependencies
and ensure correct execution order.

Closes #123
```

---

## 📊 Monitoring and Observability

### Metrics Collection

Person AI uses Prometheus for metrics collection:

```python
from ai_os.observability.metrics import MetricsCollector

# Initialize metrics collector
metrics = MetricsCollector()

# Record custom metrics
metrics.increment_counter("goals_created", {"priority": "high"})
metrics.record_histogram("task_duration", 5.2, {"task_type": "coding"})
metrics.set_gauge("active_agents", 8)
```

### Structured Logging

Person AI uses structlog for structured logging:

```python
from ai_os.observability.logging import get_logger

logger = get_logger(__name__)

# Log structured events
logger.info("goal_created", goal_id="goal_123", priority="high")
logger.error("task_failed", task_id="task_456", error="timeout")
```

### Dashboards

#### Grafana Dashboard

Import the provided Grafana dashboard for visualization:

1. Open Grafana: http://localhost:3000
2. Navigate to Dashboards → Import
3. Upload `docs/grafana-dashboard.json`
4. Select Prometheus data source

#### Dashboard Metrics

- **Goals**: Total, active, completed, failed
- **Agents**: Total, active, idle, performance
- **Tasks**: Total, pending, running, completed, failed
- **Memory**: Tier 1 usage, Tier 2 usage, vector memory
- **API**: Request rate, latency, error rate
- **LLM**: Token usage, cost, latency

### Alert Configuration

Configure alerts in Prometheus:

```yaml
groups:
  - name: person_ai_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors/sec"

      - alert: AgentUnhealthy
        expr: agent_healthy == 0
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "Agent is unhealthy"
          description: "Agent {{ $labels.agent_id }} has been unhealthy for 2 minutes"

      - alert: MemoryHighUsage
        expr: memory_usage_percent > 90
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage"
          description: "Memory usage is {{ $value }}%"
```

### Distributed Tracing

Person AI uses OpenTelemetry for distributed tracing:

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("execute_goal") as span:
    span.set_attribute("goal.id", "goal_123")
    span.set_attribute("goal.priority", "high")

    # Execute goal
    result = execute_goal(goal_id)

    span.set_attribute("result.status", result.status)
```

View traces in Jaeger: http://localhost:16686

---

## 🔧 Troubleshooting

### Common Issues

#### Issue: API returns 401 Unauthorized

**Solution**: Check your API key or JWT token:

```bash
# Verify API key
curl -H "X-API-Key: your-api-key" http://localhost:8000/health

# Get new JWT token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'
```

#### Issue: Agent fails to start

**Solution**: Check agent logs and configuration:

```bash
# Check agent logs
docker logs person-ai-agent-1

# Verify agent configuration
curl http://localhost:8000/api/v1/agents/{agent_id}
```

#### Issue: Memory stack not working

**Solution**: Check Redis and PostgreSQL connections:

```bash
# Check Redis
redis-cli ping

# Check PostgreSQL
psql -U user -d person_ai -c "SELECT 1;"

# Check memory stack logs
grep "memory" /var/log/person-ai/app.log
```

#### Issue: LLM API rate limit exceeded

**Solution**: Implement rate limiting and caching:

```python
# Enable caching in model router
export ENABLE_MODEL_CACHE=true
export MODEL_CACHE_TTL=3600

# Use multiple API keys
export ANTHROPIC_API_KEYS=key1,key2,key3
```

### Performance Tuning

#### Database Optimization

```sql
-- Add indexes for common queries
CREATE INDEX idx_goals_status ON goals(status);
CREATE INDEX idx_goals_priority ON goals(priority);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_goal_id ON tasks(goal_id);

-- Analyze query performance
EXPLAIN ANALYZE SELECT * FROM goals WHERE status = 'active';
```

#### Redis Optimization

```bash
# Configure Redis for better performance
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

#### LLM Optimization

```python
# Use streaming for faster responses
response = model.stream(prompt)

# Cache common responses
@lru_cache(maxsize=1000)
def get_cached_response(prompt_hash):
    return model.generate(prompt)

# Use smaller models for simple tasks
if task_complexity < 0.3:
    model = "claude-3-haiku-20240307"
else:
    model = "claude-3-opus-20240229"
```

### Debugging Guide

#### Enable Debug Logging

```bash
# Set log level to debug
export LOG_LEVEL=debug

# Enable debug mode
export DEBUG=true

# Restart service
systemctl restart person-ai
```

#### Use Python Debugger

```python
import pdb; pdb.set_trace()

# Or use ipdb for better debugging
import ipdb; ipdb.set_trace()
```

#### Trace API Requests

```bash
# Use curl with verbose output
curl -v http://localhost:8000/api/v1/goals

# Use httpie for better formatting
http GET http://localhost:8000/api/v1/goals X-API-Key:your-api-key
```

#### Monitor System Resources

```bash
# Check CPU usage
top

# Check memory usage
free -h

# Check disk usage
df -h

# Check network connections
netstat -tulpn
```

---

## 📖 Additional Resources

### Phase Documentation

- [Phase 1: Foundation Core](phase1.md) - Multi-model routing, tool execution, memory stack, safety systems
- [Phase 2: Cognitive Brain](phase2.md) - Identity, principles, reasoning, planning engines
- [Phase 3: Agent Orchestration](phase3.md) - Multi-agent system, collaboration, skill system
- [Phase 4: Coding Agent Environment](phase4.md) - Code sandbox, git integration, browser automation
- [Phase 5: Persistent Runtime](phase5.md) - Event loop, vector memory, observability
- [Phase 6: Self-Improvement](phase6.md) - Performance analysis, skill optimization, tool generation

### Architecture Diagrams

- [System Architecture](docs/architecture/system-architecture.md)
- [Data Flow](docs/architecture/data-flow.md)
- [Agent Collaboration Patterns](docs/architecture/agent-collaboration.md)
- [Deployment Architecture](docs/architecture/deployment.md)

### API Reference

- [REST API Reference](docs/api/rest-api.md)
- [SSE Events Reference](docs/api/sse-events.md)
- [Python Client SDK](docs/api/python-sdk.md)

### Configuration Reference

- [Environment Variables](docs/config/environment-variables.md)
- [Identity Configuration](docs/config/identity.md)
- [Principles Configuration](docs/config/principles.md)
- [Agent Configuration](docs/config/agents.md)
- [Skill System](docs/config/skills.md)

### Development Guides

- [Contributing Guide](docs/development/contributing.md)
- [Testing Guide](docs/development/testing.md)
- [Code Style Guide](docs/development/code-style.md)
- [Release Process](docs/development/release-process.md)

### Deployment Guides

- [Docker Deployment](docs/deployment/docker.md)
- [Kubernetes Deployment](docs/deployment/kubernetes.md)
- [Production Checklist](docs/deployment/production-checklist.md)
- [Scaling Guide](docs/deployment/scaling.md)

### Troubleshooting

- [Common Issues](docs/troubleshooting/common-issues.md)
- [Performance Tuning](docs/troubleshooting/performance.md)
- [Debugging Guide](docs/troubleshooting/debugging.md)
- [FAQ](docs/troubleshooting/faq.md)

### Community

- [GitHub Issues](https://github.com/your-org/person-ai/issues)
- [Discussions](https://github.com/your-org/person-ai/discussions)
- [Discord Server](https://discord.gg/person-ai)
- [Twitter](https://twitter.com/person_ai)

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

### MIT License

Copyright (c) 2024 Person AI Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## 🙏 Acknowledgments

- **Anthropic** for Claude API
- **OpenAI** for GPT API
- **LangChain** for agent framework
- **FastAPI** for web framework
- **Redis** for caching and queue
- **PostgreSQL** for persistent storage
- **Qdrant** for vector search
- **Neo4j** for knowledge graph
- **Docker** for containerization
- **Prometheus** for metrics
- **Grafana** for visualization
- **OpenTelemetry** for tracing

---

## 📞 Support

For support, please:

- Open an issue on [GitHub](https://github.com/your-org/person-ai/issues)
- Join our [Discord server](https://discord.gg/person-ai)
- Email us at support@person-ai.dev

---

**Built with ❤️ by the Person AI Team**
