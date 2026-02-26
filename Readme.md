# ⌬ TOIL CLI — Product Specification

```
⌬ TOIL
────────────────
Autonomous Engineering Engine
```

---

# 1. Product Overview

## 1.1 Purpose

**TOIL CLI** is a multi-agent autonomous engineering runtime that enables users to execute software engineering tasks through natural language via a command-line interface.

The system orchestrates specialized AI agents, developer tools, and multiple LLM backends to:

- Plan engineering tasks
- Design system architecture
- Generate and modify code
- Execute tooling
- Validate outcomes
- Learn from execution history

---

## 1.2 Core Objectives

TOIL must:

1. Operate as a **developer-first CLI tool**
2. Support **interactive and headless execution**
3. Provide **autonomous multi-agent coordination**
4. Integrate natively with SpecKit workflows
5. Maintain execution memory and learning
6. Ensure safe and observable automation

---

# 2. CLI Experience Specification

## 2.1 Interface Principles

The CLI MUST provide:

- Interactive REPL experience
- Streaming responses
- Markdown rendering
- Tool auto-execution
- Diff visualization
- Confirmation prompts for destructive actions

UX inspiration: modern AI coding CLIs.

---

## 2.2 Interactive Mode

### Command

```bash
toil
```

### Startup Output

```
🛡 toil CLI v1.0
Multi-Agent Engineering Runtime
Backend: <active_backend>
Workspace: <path>

>
```

### Behavior

- Opens persistent session
- Maintains conversational context
- Executes agents automatically
- Streams responses token-by-token

---

## 2.3 Non-Interactive Commands

| Command                      | Description                |
| ---------------------------- | -------------------------- |
| `toil run "<task>"`          | Execute task autonomously  |
| `toil plan`                  | Show execution plan        |
| `toil agents`                | List agents                |
| `toil backend switch <name>` | Change LLM backend         |
| `toil resume`                | Resume interrupted session |

---

## 2.4 Execution Modes

| Mode          | Flag              |
| ------------- | ----------------- |
| Interactive   | default           |
| Headless CI   | `--ci`            |
| JSON Output   | `--json`          |
| Dry Run       | `--dry-run`       |
| Deterministic | `--deterministic` |
| Audit Only    | `--audit`         |

---

## 2.5 Safety Modes

| Mode    | Description        |
| ------- | ------------------ |
| Safe    | Ask before writes  |
| Auto    | Full automation    |
| Sandbox | Isolated execution |

Example:

```bash
toil run "add oauth" --safe
```

---

# 3. System Architecture

```
CLI Layer
   ↓
Session Manager
   ↓
Agent Orchestrator
   ↓
LLM Router
   ↓
Tool Runtime Engine
   ↓
Memory System
   ↓
SpecKit Engine
```

---

# 4. Core Components

---

## 4.1 Session Manager

Responsibilities:

- Maintain session state
- Track open tasks
- Handle interrupts/resume
- Manage workspace context

Persisted location:

```
~/.toil/sessions/
```

---

## 4.2 Agent Orchestrator

Coordinates agents using a task lifecycle.

### Task State Machine

```
CREATED
PLANNED
APPROVED
EXECUTING
FAILED
RETRYING
COMPLETED
```

Stored in SQLite.

---

## 4.3 Agents

Each agent runs independently but communicates via orchestrator.

### Planner Agent

- Converts request → structured plan
- Estimates complexity
- Assigns agents

### Architect Agent

- Defines system design
- Enforces architecture integrity

### Code Agent

- Writes and refactors code
- Generates tests

### Executor Agent

- Runs tools and commands
- Applies patches
- Executes CI

### Reviewer Agent

- Security analysis
- Performance checks
- Code quality validation

### Prompt Optimizer Agent

- Detects weak outputs
- Improves prompts
- Performs retries

### Memory Agent

- Stores successful patterns
- Learns backend performance

---

## 4.4 Agent Arbitration

Conflict resolution strategy:

- Weighted confidence scoring
- Reviewer override authority
- Optional human approval

---

# 5. LLM Backend System

## 5.1 Supported Backends

- OpenAI
- Claude
- Ollama
- vLLM
- Azure OpenAI
- Custom REST

---

## 5.2 Adapter Interface

```python
class LLMAdapter:
    def generate(self, messages, tools=None, stream=True):
        pass
```

---

## 5.3 Routing Capabilities

System must support:

- Task-based backend selection
- Automatic fallback
- Cost-aware routing

---

# 6. Retry Intelligence Engine

### Failure Types

- Syntax failure
- Test failure
- Tool misuse
- Hallucination
- Timeout

### Behavior

1. Classify failure
2. Improve prompt context
3. Retry within limit
4. Score output quality

Prompt improvements layered as:

```
Meta Correction
Task Context
Failure Summary
Constraints
User Input
```

---

# 7. Tool Runtime Engine

Agents access tools through controlled runtime.

---

## 7.1 File Tools

- read_file
- write_file
- append_file
- delete_file
- search_in_files
- tree_view
- apply_patch
- rename_file
- create_directory

---

## 7.2 Git Tools

- git_status
- git_diff
- git_commit
- git_branch
- git_checkout
- git_log
- git_merge

---

## 7.3 Shell Tools

- run_command
- background_process
- kill_process
- capture_logs

---

## 7.4 Testing Tools

- run_pytest
- run_jest
- run_go_test
- run_gradle
- capture_coverage

---

## 7.5 Container Tools

- docker_build
- docker_run
- docker_logs
- docker_compose_up
- docker_compose_down

---

# 8. SpecKit Native Integration

Commands:

```bash
toil speckit.constitution
toil speckit.specify
toil speckit.plan
toil speckit.task
toil speckit.implement
```

### Post Execution

TOIL automatically:

- Validates output
- Runs tests
- Suggests improvements
- Retries failures

---

# 9. Memory Architecture

## 9.1 Prompt Memory (SQLite)

Stores:

- prompt
- backend
- tokens
- success score
- failure reason

Location:

```
~/.toil/prompts.db
```

---

## 9.2 Vector Memory (Optional)

Used for:

- semantic recall
- pattern reuse
- similarity search

---

## 9.3 Session Memory

Temporary runtime context.

---

# 10. Context Management Strategy

System must implement:

- Sliding window summarization
- Code chunk prioritization
- Tool output compression
- Semantic filtering

---

# 11. Observability

Stored under:

```
~/.toil/logs/
~/.toil/metrics.db
```

Tracked metrics:

- agent timeline
- tool calls
- token usage
- cost per backend
- retry history
- latency

---

# 12. Security Model

Required protections:

- encrypted API key storage
- secret redaction
- .env detection
- credential leak prevention

Middleware MUST sanitize context before LLM calls.

---

# 13. Plugin System

Directory:

```
~/.toil/plugins/
```

Plugins may add:

- agents
- tools
- validators
- LLM adapters

---

# 14. Workspace Management

Commands:

```bash
toil workspace create <name>
toil workspace switch <name>
```

Supports multiple projects.

---

# 15. Configuration

`~/.toil/config.yaml`

```yaml
backend:
  default: claude
  temperature: 0.3
  retry_limit: 3

agents:
  planner: enabled
  reviewer: enabled
  optimizer: enabled

speckit:
  auto_validate: true
  auto_retry: true
```

---

# 16. ANSI Branding Theme

### Default Theme

- Symbol: Bright Cyan
- Title: Bold White
- Lines: Dim Gray

```bash
\033[96m ⌬ \033[1;37m TOIL\033[0m
\033[90m ─────────────\033[0m
\033[90m Autonomous Engineering Engine\033[0m
```

---

# 17. Technology Requirements

## Primary Language

**Python (Required)**

Reasons:

- Mature CLI ecosystem
- Strong LLM integrations
- Async capabilities
- Fast iteration
- Easy packaging

Suggested stack:

- Typer / Click — CLI
- Rich — UI rendering
- asyncio — orchestration
- SQLite — persistence
- Pydantic — schemas

---

# 18. Repository Structure

```
toil/
 ├── cli/
 ├── agents/
 ├── orchestrator/
 ├── llm/
 ├── tools/
 ├── speckit/
 ├── memory/
 ├── retry_engine/
 ├── session/
 ├── config/
 └── core/
```

---

# 19. Core Identity (Product Axis)

TOIL SHALL prioritize:

1. **SpecKit-native autonomous execution**
2. **Self-improving multi-LLM engineering runtime**
