# Phase 4: Coding Agent Environment — Detailed Implementation Plan

> **Cognitive AI OS** · Weeks 12–15 · 6 Features · 34 Tasks · 18 Acceptance Tests

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [What Phase 3 Must Have Delivered](#2-what-phase-3-must-have-delivered)
3. [Build Order](#3-build-order)
4. [Repository Changes](#4-repository-changes)
5. [Week-by-Week Plan](#5-week-by-week-plan)
   - [Week 12 — Secure sandbox + terminal + filesystem](#week-12--secure-sandbox--terminal--filesystem)
   - [Week 13 — Git workflow tool](#week-13--git-workflow-tool)
   - [Week 14 — Browser control + test runner](#week-14--browser-control--test-runner)
   - [Week 15 — Full CodingAgent integration + demo](#week-15--full-codingagent-integration--demo)
6. [Feature Specifications](#6-feature-specifications)
   - [F4.1 Secure code execution sandbox](#f41-secure-code-execution-sandbox)
   - [F4.2 Terminal tool + filesystem tool](#f42-terminal-tool--filesystem-tool)
   - [F4.3 Git workflow tool](#f43-git-workflow-tool)
   - [F4.4 Browser control tool (Playwright)](#f44-browser-control-tool-playwright)
   - [F4.5 Test runner + code quality tool](#f45-test-runner--code-quality-tool)
   - [F4.6 CodingAgent — full workflow integration](#f46-codingagent--full-workflow-integration)
7. [Sandbox Architecture](#7-sandbox-architecture)
8. [Tool Permission Matrix](#8-tool-permission-matrix)
9. [CodingAgent LangGraph Workflow (Extended)](#9-codingagent-langgraph-workflow-extended)
10. [Data Models & Schemas](#10-data-models--schemas)
11. [Technology Stack Additions](#11-technology-stack-additions)
12. [Coding Agent Demo](#12-coding-agent-demo)
13. [Risk Register](#13-risk-register)
14. [Definition of Done](#14-definition-of-done)

---

## 1. Executive Summary

Phase 4 gives the system **hands**. Where Phase 3 built agents that can reason and collaborate, Phase 4 gives the `CodingAgent` the ability to actually write, run, test, debug, and commit real code — all inside an isolated, resource-constrained Docker sandbox.

At the end of Week 15, the system can:

- Execute arbitrary shell commands in an isolated Docker container
- Read, write, and search files with atomic writes and path-safety validation
- Run the full git lifecycle: clone, branch, commit, push, and create PRs
- Control a headless browser for research, data extraction, and visual verification
- Execute test suites, parse results, measure coverage, lint code, and parse ASTs
- Take a coding task from natural language description to a committed, tested, PR-ready implementation — autonomously

**The system becomes equivalent to OpenDevin / Claude Code in capability.**

```
Phase 3 was:  CodingAgent writes code → stubs git commit → emits result
Phase 4 is:   CodingAgent writes code → runs tests → fixes failures → commits to branch → opens PR
```

### What changes from Phase 3

| Dimension      | Phase 3              | Phase 4                                             |
| -------------- | -------------------- | --------------------------------------------------- |
| Code execution | `subprocess` on host | Docker sandbox (isolated, resource-limited)         |
| Git operations | Stub commit          | Full clone → branch → commit → push → PR            |
| Browser        | Not available        | Playwright headless Chromium in sandbox             |
| Testing        | No runner            | pytest/jest/go-test with JUnit XML parsing          |
| Code quality   | None                 | ruff lint + tree-sitter AST parsing                 |
| Safety         | Permission scopes    | Permission scopes + Docker seccomp + network policy |

---

## 2. What Phase 3 Must Have Delivered

Before starting Phase 4, verify all Phase 3 acceptance criteria pass:

| Module                 | Required capability                                                               |
| ---------------------- | --------------------------------------------------------------------------------- |
| `agent_manager`        | 5 agent types spawn/terminate; `AgentLimitExceeded` on overflow                   |
| `langgraph_workflows`  | All 5 agent workflows run; checkpoints persist to Redis                           |
| `collaboration_engine` | `AgentBus` delivers messages < 100ms; `SharedWorkspace` conflict resolution works |
| `skill_system`         | 6 built-in skills loadable; cache hits on identical inputs                        |
| `agent_monitor`        | Stuck detection < 40s; loop detection within one poll cycle                       |

> **Do not start Phase 4 if any Phase 3 acceptance test is failing.**

---

## 3. Build Order

```
1. SandboxManager          ← Docker container lifecycle; all tools run inside sandbox
         ↓
2. BashTool (sandboxed)    ← replaces Phase 1 host-based BashTool with sandbox version
         ↓
3. FileTool (sandboxed)    ← replaces Phase 1 host-based FileTool with sandbox version
         ↓
4. GitTool                 ← depends on BashTool + FileTool + secrets vault (for push auth)
         ↓
5. BrowserTool             ← Playwright inside sandbox; depends on SandboxManager
         ↓
6. TestRunnerTool          ← depends on BashTool (runs test commands in sandbox)
   + CodeQualityTool
         ↓
7. CodingAgent (extended)  ← replaces Phase 3 stub with full workflow using all Phase 4 tools
```

---

## 4. Repository Changes

```
ai_os/
├── core/                            # Phase 1 (unchanged)
├── cognitive/                       # Phase 2 (unchanged)
├── planning/                        # Phase 2 (unchanged)
├── agents/                          # Phase 3 — CodingAgent workflow REPLACED
│   ├── workflows/
│   │   └── coding_workflow.py       # REPLACED: full 9-node workflow
│   └── types/
│       └── coding_agent.py          # UPDATED: uses Phase 4 tools
│
├── sandbox/                         # NEW in Phase 4
│   ├── manager.py                   # SandboxManager: create, exec, destroy
│   ├── config.py                    # Resource limits, network policies, seccomp
│   ├── workspace.py                 # SessionWorkspace: volume management
│   └── monitor.py                  # Resource usage monitor (CPU, memory, disk)
│
├── tools/                           # EXTENDED in Phase 4
│   ├── base.py                      # Phase 1 (unchanged)
│   ├── bash_tool.py                 # REPLACED: sandbox-based execution
│   ├── file_tool.py                 # REPLACED: sandbox-based + path validation
│   ├── git_tool.py                  # NEW
│   ├── browser_tool.py              # NEW
│   ├── test_runner_tool.py          # NEW
│   ├── code_quality_tool.py        # NEW
│   └── executor.py                  # UPDATED: routes sandboxed vs. non-sandboxed tools
│
├── prompts/
│   └── agents/
│       └── coding_agent.yaml        # UPDATED: extended system prompt
│
├── docker/
│   ├── sandbox/
│   │   ├── Dockerfile               # NEW: sandbox image
│   │   ├── seccomp.json             # NEW: seccomp syscall filter
│   │   └── entrypoint.sh           # NEW: workspace init script
│   └── docker-compose.yml           # UPDATED: add sandbox network config
│
└── tests/
    ├── test_sandbox.py              # NEW
    ├── test_bash_tool_sandboxed.py  # NEW
    ├── test_file_tool_sandboxed.py  # NEW
    ├── test_git_tool.py             # NEW
    ├── test_browser_tool.py         # NEW
    ├── test_test_runner.py          # NEW
    └── test_coding_agent_e2e.py    # NEW
```

---

## 5. Week-by-Week Plan

### Week 12 — Secure sandbox + terminal + filesystem

> Days 56–60. Build the security boundary first, then the tools that operate inside it.

#### Day 56: Sandbox Docker image + SandboxManager

1. Write `docker/sandbox/Dockerfile`:
   - Base: `python:3.11-slim`
   - Install: `git`, `curl`, `ripgrep`, `nodejs`, `npm`, `go` (multi-language support)
   - Install: `pytest`, `ruff`, `tree-sitter` Python bindings
   - Non-root user: `sandbox` (uid 1000) — never run as root inside sandbox
   - Working directory: `/workspace`
2. Write `docker/sandbox/seccomp.json`: block syscalls `mount`, `ptrace`, `kexec_load`, `open_by_handle_at`, `perf_event_open`, `finit_module`, `init_module`
3. Implement `SandboxConfig` dataclass:
   ```python
   SandboxConfig {
       image: str = "ai_os_sandbox:latest"
       network: NetworkPolicy     # NONE | RESTRICTED | FULL
       cpu_limit: float = 2.0     # cores
       mem_limit_mb: int = 2048   # MB
       disk_limit_gb: int = 5     # GB
       lifetime_seconds: int = 7200  # 2h max
       session_id: str
   }
   ```
4. Implement `SandboxManager.create(config) → SandboxHandle`: `docker.from_env().containers.run(..., detach=True)`
5. Implement `SandboxManager.exec(handle, command, env, timeout) → ExecResult`
6. Implement `SandboxManager.destroy(handle)`: `container.stop()` + `container.remove()`
7. Implement `SessionWorkspace`: named Docker volume `workspace-{session_id}`, mounted at `/workspace`
8. Write tests: network request from NONE policy sandbox gets `ECONNREFUSED`; OOM process killed

#### Day 57: Resource monitor + sandbox lifecycle

1. Implement `SandboxResourceMonitor`: poll `container.stats()` every 5s
2. On CPU > limit for 30s consecutive: emit `ResourceAlert` to `AgentMonitor`
3. On memory > limit: `container.kill(signal='SIGKILL')`, raise `SandboxOOMError`
4. On disk write > limit: emit `DiskLimitAlert`, block further `FileTool.write` operations
5. On lifetime exceeded: graceful `container.stop(timeout=10)` then `container.remove()`
6. Register sandbox lifetime in Redis: `sandbox:{session_id}:created_at` with TTL = lifetime
7. Write tests: container removed within 5s of session end; OOM raises correct error

#### Days 58–59: BashTool (sandboxed)

1. **Replace** Phase 1 `BashTool` with sandbox-based version
2. Implement `BashTool.execute(command, timeout=30)`:
   - Get or create sandbox for current session via `SandboxManager`
   - `SandboxManager.exec(handle, command, timeout)` — streams stdout/stderr via Docker exec API
   - Capture stdout and stderr **separately** in two asyncio streams
   - Return `BashResult {stdout, stderr, exit_code, duration_ms}`
3. Implement command pre-processing: strip leading/trailing whitespace, validate no null bytes
4. **Streaming output**: yield stdout lines as they arrive (not buffer entire output)
5. Write tests: `echo hello` → `{stdout: "hello\n", stderr: "", exit_code: 0}`; hanging process killed at timeout

#### Day 60: FileTool (sandboxed)

1. **Replace** Phase 1 `FileTool` with sandbox-based version
2. Implement `FileTool.read(path) → FileReadResult {content, size_bytes, last_modified}`:
   - Resolve path relative to `/workspace` — reject any path containing `..` or absolute paths outside workspace
   - Execute `cat {path}` via `BashTool` in sandbox
3. Implement `FileTool.write(path, content) → FileWriteResult`:
   - Validate path (no `..`, no symlinks to outside workspace)
   - Create parent dirs: `mkdir -p $(dirname {path})`
   - Atomic write: write to `{path}.tmp` → `mv {path}.tmp {path}`
4. Implement `FileTool.search(pattern, path=".") → SearchResult`:
   - Run `rg --json {pattern} {path}` via `BashTool`
   - Parse ripgrep JSON output into `list[SearchMatch {file, line, content}]`
5. Implement `FileTool.tree(path=".", max_depth=5) → TreeResult`:
   - Run `find {path} -maxdepth {max_depth} | head -200` via `BashTool`
   - Parse into `list[FileEntry {path, type, size}]`
6. Write tests: path traversal `../../etc/passwd` raises `PathSecurityError`; atomic write confirmed

---

### Week 13 — Git workflow tool

> Days 61–65. Full git lifecycle from clone to PR creation.

#### Day 61: GitTool foundation — init, clone, status

1. Implement `GitTool` wrapping `GitPython` (`gitpython` library)
2. All git operations execute **inside the sandbox** via `BashTool` (not GitPython directly — GitPython runs in host; use `BashTool` to run `git` CLI in sandbox)
3. Implement `GitTool.init(path="/workspace") → GitResult`
4. Implement `GitTool.clone(url, dest="/workspace") → GitResult`:
   - Requires `HTTP_GET` permission scope (for HTTPS clone) or `SSH_KEY` scope (for SSH)
   - Inject credentials from secrets vault: `GIT_ASKPASS` env var or `~/.netrc`
   - Shallow clone for large repos: `--depth=1` unless `full_clone=True`
5. Implement `GitTool.status() → GitStatus {staged, unstaged, untracked}`
6. Implement `GitTool.log(n=10) → list[GitCommit {sha, message, author, date}]`
7. Write tests: `init` creates `.git` directory; `clone` succeeds on public repo

#### Day 62: Branch + staging + commit

1. Implement `GitTool.branch(name) → GitResult`:
   - Enforce naming convention: `feature/{task_id}/{slug}` or `fix/{task_id}/{slug}`
   - Raise `InvalidBranchNameError` if convention violated
   - Execute: `git checkout -b {name}`
2. Implement `GitTool.add(files: list[str] | None = None) → GitResult`:
   - `files=None` → `git add -A` (all changes)
   - `files=[...]` → `git add {file1} {file2} ...`
3. Implement `GitTool.commit(message) → GitResult`:
   - Set commit identity: `git config user.name "AI Agent"` and `git config user.email "agent@system.local"`
   - Validate staging area is not empty — raise `EmptyCommitError` if nothing staged
   - Execute: `git commit -m "{message}"`
   - Return `GitResult {sha: str, files_changed: int, insertions: int, deletions: int}`
4. Implement `GitTool.diff(staged=False) → DiffSummary`:
   - Parse unified diff from `git diff` or `git diff --staged`
   - Return `DiffSummary {files_changed: list[FileDiff], total_insertions, total_deletions}`
5. Write tests: empty staging area raises `EmptyCommitError`; branch name with wrong convention raises error

#### Day 63: Push + PR creation

1. Implement `GitTool.push(remote="origin", branch=None) → GitResult`:
   - Requires `PUSH_ALLOWED` permission scope — raise `PermissionDenied` if not in scope
   - Inject GitHub/GitLab token from secrets vault into git credential store
   - Execute: `git push {remote} {branch} --set-upstream`
2. Implement `GitTool.create_pr(title, body, base="main") → PRResult`:
   - Calls **GitHub REST API** via `HttpTool` (not git CLI)
   - `POST /repos/{owner}/{repo}/pulls`
   - Auth: `Authorization: Bearer {github_token}` from secrets vault
   - Returns `PRResult {url, number, title, state}`
3. Implement `GitTool.list_branches() → list[str]`
4. Implement `GitTool.checkout(branch) → GitResult`
5. Write tests: push without `PUSH_ALLOWED` scope raises `PermissionDenied`; PR creation returns valid URL (mock GitHub API)

#### Days 64–65: DiffFormatter + full git integration test

1. Implement `DiffFormatter.parse(unified_diff: str) → DiffSummary`:
   - Parse `+++ b/file`, `--- a/file` headers
   - Parse hunk headers `@@ -N,M +N,M @@`
   - Count insertions (lines starting with `+`) and deletions (lines starting with `-`)
2. Implement `DiffFormatter.to_summary(diff_summary) → str`: human-readable one-line per file
3. Integration test — full workflow:
   ```
   init workspace → create file → git init → branch → add → commit → push (mock) → create PR (mock)
   ```
4. Integration test — conflict scenario:
   ```
   Two agents try to commit to same branch → second commit fails → surfaces ConflictReport
   ```

---

### Week 14 — Browser control + test runner

> Days 66–70. Playwright headless browser and complete code quality toolchain.

#### Day 66: BrowserTool — Playwright setup

1. Install Playwright inside sandbox Docker image: `playwright install chromium --with-deps`
2. Implement `BrowserTool` using `playwright.async_api`:
   - Launch chromium in **headless mode** inside the sandbox container
   - Each operation uses a **new browser context** (clean state, no cookie sharing)
   - Browser network policy: `RESTRICTED` (can access web but no localhost)
3. Implement `BrowserTool.navigate(url, timeout_ms=30000) → NavigateResult {title, url, status_code}`
4. Implement `BrowserTool.screenshot(full_page=False) → bytes`:
   - Returns PNG bytes
   - Max resolution: 1280×800
   - Encode as base64 for API responses
5. Write tests: `navigate("https://example.com")` → `title="Example Domain"`; timeout raises `BrowserTimeoutError`

#### Day 67: BrowserTool — interaction + extraction

1. Implement `BrowserTool.click(selector) → ClickResult`:
   - Wait for element with `page.wait_for_selector(selector, timeout=10000)`
   - Execute `page.click(selector)`
2. Implement `BrowserTool.type(selector, text) → TypeResult`:
   - Click element first, then `page.fill(selector, text)`
3. Implement `BrowserTool.extract(schema: dict) → dict`:
   - Take a screenshot → send to vision model with extraction schema
   - Model returns structured JSON matching the schema
   - Parse and validate against schema before returning
4. Implement `BrowserTool.get_text(selector=None) → str`:
   - `selector=None` → `page.inner_text("body")`
   - `selector` → `page.inner_text(selector)`
5. Implement `BrowserTool.wait_for(condition: str, timeout_ms=10000)`:
   - Conditions: `"load"`, `"networkidle"`, `"selector:{css}"`, `"url:{pattern}"`
6. Write tests: `click` on non-existent selector raises `ElementNotFoundError`; `extract` returns schema-matching dict

#### Days 68–69: TestRunnerTool

1. Implement `TestRunnerTool` with framework auto-detection:
   - Detect framework: look for `pytest.ini`/`pyproject.toml[tool.pytest]` (pytest), `package.json[jest]` (jest), `go.mod` (go test)
2. Implement `TestRunnerTool.run(path=".", framework=None) → TestResult`:

   ```python
   TestResult {
       passed: int
       failed: int
       errors: list[TestError]
       skipped: int
       duration_ms: int
       framework: str
   }

   TestError {
       test_name: str
       file: str
       line: int
       message: str
       stdout: str
   }
   ```

3. **pytest**: run `pytest --tb=short --junit-xml=/tmp/results.xml {path}` via `BashTool`; parse JUnit XML
4. **jest**: run `jest --json --outputFile=/tmp/results.json {path}` via `BashTool`; parse JSON output
5. **go test**: run `go test -v -json {path}` via `BashTool`; parse go JSON test events
6. Implement `TestRunnerTool.coverage(path=".") → CoverageReport`:
   - Run `pytest --cov={path} --cov-report=json:/tmp/coverage.json` via `BashTool`
   - Parse `coverage.json` → `CoverageReport {overall_pct, files: list[FileCoverage]}`
   - Emit `CoverageAlert` if `overall_pct < COVERAGE_THRESHOLD` (default 70%)
7. Write tests: one passing + one failing test returns `TestResult {passed:1, failed:1}`; JUnit XML parsed correctly

#### Day 70: CodeQualityTool + ASTTool

1. Implement `CodeQualityTool.lint(path, language="python") → LintReport`:
   - Python: `ruff check {path} --output-format=json` via `BashTool`
   - JavaScript: `eslint {path} --format=json` via `BashTool`
   - Parse JSON output → `LintReport {issues: list[LintIssue], total_errors, total_warnings}`
   ```python
   LintIssue {
       file: str
       line: int
       column: int
       code: str       # e.g. "E501", "no-unused-vars"
       message: str
       severity: str   # error | warning
   }
   ```
2. Implement `ASTTool.parse(path, language="python") → ASTSummary`:
   - Python: use `tree-sitter` Python grammar
   - Parse → `ASTSummary {functions: list[FunctionDef], classes: list[ClassDef], imports: list[Import]}`
   ```python
   FunctionDef { name, file, line, parameters: list[str], return_type: str | None, docstring: str | None }
   ClassDef    { name, file, line, methods: list[str], bases: list[str] }
   Import      { module, alias, line }
   ```
3. Implement `ASTTool.find_function(name, path) → FunctionDef | None`
4. Implement `ASTTool.get_dependencies(path) → list[Import]`: all imports in a file or directory
5. Write tests: `lint` on a file with known ruff violation returns correct `LintIssue`; `parse` on 200-line Python file returns correct function list

---

### Week 15 — Full CodingAgent integration + demo

> Days 71–75. Wire all Phase 4 tools into the extended CodingAgent workflow, end-to-end testing, and demo.

#### Days 71–72: CodingAgent workflow extension

Replace Phase 3 `CodingAgent` stub workflow with full 9-node LangGraph workflow:

```
understand_task → research_codebase → plan_implementation
                                              ↓
                                        write_code
                                              ↓
                                         run_tests ──(fail, retry ≤ 3)──→ analyze_failure
                                              ↓ (pass)                          ↓
                                          lint_code                        fix_code ──┐
                                              ↓                                       │
                                       commit_changes                    run_tests ←──┘
                                              ↓
                                         create_pr
                                              ↓
                                       report_result
```

1. `understand_task`: ReAct reasoning to clarify requirements, identify files to modify, plan approach
2. `research_codebase`: `FileTool.tree()` + `FileTool.read()` on relevant files + `ASTTool.parse()` for structure
3. `plan_implementation`: ToT strategy: generate 2–3 implementation approaches, select best
4. `write_code`: `CODING` model call → `FileTool.write()` for each file
5. `run_tests`: `TestRunnerTool.run()` + parse `TestResult`
6. `analyze_failure`: read `TestResult.errors` → CoT: "what caused this failure?" → produce patch plan
7. `fix_code`: apply patches via `FileTool.write()`; max 3 cycles before escalating
8. `lint_code`: `CodeQualityTool.lint()` → if errors > 0, fix them (one auto-fix pass only)
9. `commit_changes`: `GitTool.add()` + `GitTool.commit()` with descriptive message
10. `create_pr`: `GitTool.push()` + `GitTool.create_pr()` with summary from `reasoning_engine`
11. `report_result`: write to `SharedWorkspace` + emit `RESULT_READY` on `AgentBus`

#### Days 73–74: End-to-end integration + edge cases

1. Integration test: "write a function to compute fibonacci(n)" → code written → tests pass → PR created
2. Integration test: "fix the bug in utils.py" (intentional bug seeded) → agent finds it, fixes, tests pass
3. Edge case: test failure persists after 3 cycles → `HumanEscalation` raised with full context
4. Edge case: git push fails (mock 403) → agent surfaces error with explanation, not crash
5. Edge case: `BrowserTool.navigate` timeout → agent retries once, then marks task `FAILED` with reason
6. Security test: agent attempts `FileTool.read("/etc/passwd")` → `PathSecurityError`; agent handles gracefully
7. Budget test: coding task exceeds session cost limit → `AgentMonitor` hard-stops; task marked `BLOCKED`

#### Day 75: Demo + acceptance tests

1. Run Phase 4 acceptance demo (see Section 12)
2. Run all 18 acceptance tests: `pytest -m acceptance -k phase4`
3. Security audit: verify no sandbox escape is possible via any tool combination
4. Performance benchmark: CodingAgent end-to-end for "write hello world CLI" < 90s wall clock
5. Coverage check: all Phase 4 modules ≥ 80% test coverage

---

## 6. Feature Specifications

---

### F4.1 Secure code execution sandbox

> **Tag:** Security · **Week:** 12, Days 56–57

#### Purpose

Every code execution happens inside an **isolated Docker container** with strict resource limits, configurable network access, a non-root user, and an ephemeral filesystem. The sandbox is the security boundary for all Phase 4 tools — no tool can affect the host system.

#### Inputs

```python
SandboxRequest {
    image: str = "ai_os_sandbox:latest"
    command: str
    env: dict[str, str] = {}
    timeout_seconds: int = 30
    network: NetworkPolicy       # NONE | RESTRICTED | FULL
    cpu_limit: float = 2.0       # cores
    mem_limit_mb: int = 2048
    session_id: str
}

class NetworkPolicy(str, Enum):
    NONE       = "none"          # no network access (default)
    RESTRICTED = "restricted"    # web access, no localhost
    FULL       = "full"          # unrestricted (requires explicit scope)
```

#### Outputs

```python
ExecResult {
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    resource_usage: ResourceUsage
}

ResourceUsage {
    cpu_percent: float
    mem_mb: float
    disk_write_mb: float
}

SandboxHandle {
    container_id: str
    session_id: str
    created_at: datetime
    config: SandboxConfig
    status: str             # running | stopped | oom_killed
}
```

#### Docker Run Configuration

```python
container = docker_client.containers.run(
    image=config.image,
    command="sleep infinity",       # kept alive; exec commands via docker exec
    detach=True,
    network_mode=config.network.value,
    mem_limit=f"{config.mem_limit_mb}m",
    nano_cpus=int(config.cpu_limit * 1e9),
    read_only=False,
    user="1000:1000",              # non-root sandbox user
    security_opt=[
        "no-new-privileges:true",
        f"seccomp={SECCOMP_PROFILE_PATH}"
    ],
    cap_drop=["ALL"],              # drop all Linux capabilities
    cap_add=["CHOWN", "DAC_OVERRIDE", "SETUID", "SETGID"],  # minimal required
    volumes={
        f"workspace-{config.session_id}": {
            "bind": "/workspace",
            "mode": "rw"
        }
    },
    tmpfs={"/tmp": "size=512m"},   # ephemeral /tmp
    environment=config.env,
    labels={
        "ai_os.session_id": config.session_id,
        "ai_os.created_at": datetime.utcnow().isoformat()
    }
)
```

#### seccomp Profile (blocked syscalls)

```json
{
  "defaultAction": "SCMP_ACT_ALLOW",
  "syscalls": [
    {
      "names": [
        "mount",
        "umount",
        "umount2",
        "ptrace",
        "kexec_load",
        "kexec_file_load",
        "open_by_handle_at",
        "perf_event_open",
        "finit_module",
        "init_module",
        "delete_module",
        "syslog",
        "setns",
        "unshare",
        "pivot_root",
        "chroot"
      ],
      "action": "SCMP_ACT_ERRNO"
    }
  ]
}
```

#### Contracts & Invariants

- Default `network: NONE` — agent must explicitly request `RESTRICTED` or `FULL` scope
- `FULL` network requires `NETWORK_FULL` permission scope in `SpawnRequest.tool_scope`
- Container runs as uid 1000 (`sandbox` user) — never root
- Host filesystem is **never** mounted — only named `workspace-{session_id}` volume
- Sandbox lifetime: max 2h (`SANDBOX_MAX_LIFETIME_S` env var), auto-destroyed on session end
- Disk write > 5GB: block further writes via `DiskLimitAlert`; existing data preserved
- OOM kill raises `SandboxOOMError` with `resource_usage` at time of kill

#### Implementation Steps

1. Write `docker/sandbox/Dockerfile`: base `python:3.11-slim`, install tools, create `sandbox` user (uid 1000)
2. Write `docker/sandbox/seccomp.json` with blocked syscall list
3. Define `SandboxConfig`, `SandboxHandle`, `ExecResult`, `NetworkPolicy` dataclasses
4. Implement `SandboxManager.create(config) → SandboxHandle`
5. Implement `SandboxManager.exec(handle, command, timeout) → ExecResult`: `container.exec_run()`
6. Implement `SandboxManager.destroy(handle)`: `container.stop(timeout=10)` + `container.remove()`
7. Implement `SandboxResourceMonitor`: background task polling `container.stats(stream=False)`
8. Implement `SessionWorkspace`: create/get/destroy named Docker volume per session

#### Acceptance Criteria

- [ ] Network request from inside `NONE` policy sandbox receives `ECONNREFUSED` or `ENETUNREACH`
- [ ] Memory-exceeding process is killed and `SandboxOOMError` is raised with resource stats
- [ ] Sandbox container is removed within 5s of `SandboxManager.destroy()` call
- [ ] Container runs as uid 1000 — `whoami` inside sandbox returns `sandbox`, not `root`

---

### F4.2 Terminal tool + filesystem tool

> **Tag:** Code tools · **Week:** 12, Days 58–60

#### Purpose

The agent's primary hands. `BashTool` executes shell commands inside the sandbox with streaming output. `FileTool` provides structured, safe file operations with path validation, atomic writes, and fast search. Both **replace** the Phase 1 host-based versions.

#### BashTool Inputs/Outputs

```python
# Input
BashInput {
    command: str
    timeout_seconds: int = 30       # max 300
    working_dir: str = "/workspace"
    env_overrides: dict = {}
}

# Output
BashResult {
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    timed_out: bool
}
```

#### FileTool Operations

```python
class FileOp(str, Enum):
    READ   = "read"
    WRITE  = "write"
    SEARCH = "search"
    TREE   = "tree"
    DELETE = "delete"   # requires FILESYSTEM_WRITE + risk level 6 (harm classifier)

FileInput {
    op: FileOp
    path: str                   # relative to /workspace
    content: str | None         # for WRITE
    pattern: str | None         # for SEARCH (regex or literal)
    max_depth: int = 5          # for TREE
}

FileResult {
    # READ
    content: str | None
    size_bytes: int | None
    last_modified: str | None

    # WRITE
    bytes_written: int | None
    path_created: bool | None

    # SEARCH
    matches: list[SearchMatch] | None

    # TREE
    entries: list[FileEntry] | None
}

SearchMatch { file: str, line: int, column: int, content: str }
FileEntry   { path: str, type: str, size_bytes: int }
```

#### Path Security Rules

```python
def validate_path(path: str, workspace: str = "/workspace") -> str:
    """
    Resolve path relative to workspace. Reject:
    - Absolute paths outside workspace
    - Path traversal: any component is ".."
    - Symlinks pointing outside workspace
    - Paths containing null bytes
    Raises PathSecurityError with the attempted path.
    """
    if "\x00" in path:
        raise PathSecurityError(f"Null byte in path: {path!r}")

    resolved = os.path.realpath(os.path.join(workspace, path))

    if not resolved.startswith(workspace):
        raise PathSecurityError(
            f"Path {path!r} resolves outside workspace: {resolved}"
        )

    return resolved
```

#### Atomic Write Pattern

```python
async def atomic_write(path: str, content: str) -> None:
    """Write via temp file to prevent partial writes."""
    tmp_path = path + ".tmp"
    # Write to temp file in sandbox
    await bash_tool.execute(f"cat > {tmp_path} << 'EOF'\n{content}\nEOF")
    # Atomic rename
    await bash_tool.execute(f"mv {tmp_path} {path}")
```

#### Contracts & Invariants

- All paths resolved relative to `/workspace` — no absolute paths outside workspace ever succeed
- `FileTool.write()` creates parent directories automatically (`mkdir -p`)
- `FileTool.write()` uses atomic write (temp file + rename) — no partial writes
- `FileTool.search()` uses `ripgrep` — must complete in < 500ms on a 10k-file repo
- `BashTool` streams stdout/stderr separately — agent always has access to both
- `BashTool` timeout: default 30s, max 300s; process killed with `SIGKILL` on timeout (not `SIGTERM`)

#### Implementation Steps

1. Implement `BashTool.execute()`: call `SandboxManager.exec()` + stream stdout/stderr via asyncio
2. Implement path validation in `FileTool.__init__`: pre-compile security rules
3. Implement `FileTool.read()`: validate path → `cat {path}` via `BashTool`
4. Implement `FileTool.write()`: validate path → `mkdir -p` → atomic write → verify
5. Implement `FileTool.search()`: `rg --json {pattern} {path}` → parse JSON output
6. Implement `FileTool.tree()`: `find {path} -maxdepth {depth}` → parse into `FileEntry` list
7. Implement `FileTool.delete()`: validate path + harm_classifier score ≥ 6 + `rm {path}`

#### Acceptance Criteria

- [ ] `BashTool` `echo hello` returns `{stdout: "hello\n", stderr: "", exit_code: 0}`
- [ ] `FileTool.write()` then `FileTool.read()` returns byte-for-byte identical content
- [ ] Path traversal attempt (`../../etc/passwd`) raises `PathSecurityError` before any exec
- [ ] Hanging `BashTool` command terminates at timeout + 500ms and returns `{timed_out: true}`

---

### F4.3 Git workflow tool

> **Tag:** Code tools · **Week:** 13, Days 61–65

#### Purpose

Full git lifecycle from `init` to PR creation. The agent can work on named feature branches, inspect commit history, push to remote repositories, and open pull requests via the GitHub/GitLab API — without human involvement.

#### Inputs

```python
GitOp {
    op: GitOperation    # INIT | CLONE | BRANCH | ADD | COMMIT | DIFF |
                        # PUSH | STATUS | LOG | CHECKOUT | LIST_BRANCHES | CREATE_PR
    # op-specific fields:
    url: str | None             # CLONE
    dest: str | None            # CLONE destination path
    name: str | None            # BRANCH name
    files: list[str] | None     # ADD specific files (None = all)
    message: str | None         # COMMIT message
    remote: str = "origin"      # PUSH remote
    branch: str | None          # PUSH/CHECKOUT branch name
    base: str = "main"          # CREATE_PR base branch
    title: str | None           # CREATE_PR
    body: str | None            # CREATE_PR description
    full_clone: bool = False     # CLONE with full history (default: shallow)
}
```

#### Outputs

```python
GitResult {
    success: bool
    op: GitOperation
    sha: str | None             # COMMIT result
    branch: str | None          # current branch after op
    files_changed: int | None
    insertions: int | None
    deletions: int | None
    message: str                # human-readable result summary
}

DiffSummary {
    files: list[FileDiff]
    total_insertions: int
    total_deletions: int
    total_files_changed: int
}

FileDiff {
    path: str
    insertions: int
    deletions: int
    status: str     # modified | added | deleted | renamed
}

PRResult {
    url: str
    number: int
    title: str
    state: str      # open | closed | merged
    base_branch: str
    head_branch: str
}
```

#### Branch Naming Convention

```python
BRANCH_PATTERN = re.compile(
    r'^(feature|fix|chore|docs|test)/'   # type prefix
    r'[a-z0-9_-]+'                        # task_id or slug
    r'(/[a-z0-9_-]+)?$'                  # optional sub-slug
)

# Valid examples:
# feature/task_abc123/add-auth
# fix/task_def456/null-pointer
# chore/task_ghi789

def validate_branch_name(name: str) -> None:
    if not BRANCH_PATTERN.match(name):
        raise InvalidBranchNameError(
            f"Branch '{name}' violates naming convention. "
            f"Expected: feature|fix|chore|docs|test/{{task_id}}/{{slug}}"
        )
```

#### PR Creation API Call

```python
async def create_pr(title: str, body: str, head: str, base: str = "main") -> PRResult:
    token = await secrets.get("prod/github/api_token")
    repo_url = await get_remote_url()  # parse from git config
    owner, repo = parse_github_repo(repo_url)

    response = await http_tool.execute(HttpInput(
        op=HttpOp.POST,
        url=f"https://api.github.com/repos/{owner}/{repo}/pulls",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        },
        body={
            "title": title,
            "body": body,
            "head": head,
            "base": base,
            "draft": False
        }
    ))

    return PRResult(
        url=response.json["html_url"],
        number=response.json["number"],
        title=response.json["title"],
        state=response.json["state"],
        base_branch=base,
        head_branch=head
    )
```

#### Contracts & Invariants

- All git operations execute `git` CLI inside sandbox via `BashTool`
- Commit author always set to `"AI Agent <agent@system.local>"` — never user's identity
- Branch names must match `BRANCH_PATTERN` — `InvalidBranchNameError` otherwise
- `PUSH` requires `PUSH_ALLOWED` permission scope — `PermissionDenied` if absent
- GitHub token injected from secrets vault at call time — never stored in git config files
- Shallow clone (`--depth=1`) is default — use `full_clone=True` only when history is needed
- PR body auto-generated by `reasoning_engine` summarizing what changed and why

#### Implementation Steps

1. Implement `GitTool` class with `execute_git_command(args) → BashResult` helper
2. Implement `init`, `clone`, `status`, `log` (Day 61)
3. Implement `branch`, `add`, `commit`, `diff` (Day 62)
4. Implement `push`, `create_pr` (Day 63)
5. Implement `DiffFormatter.parse(unified_diff)` (Day 64)
6. Full integration test (Day 65)

#### Acceptance Criteria

- [ ] Full workflow: `init` → `branch` → `FileTool.write` → `add` → `commit` → succeeds end-to-end
- [ ] `commit` without staged files raises `EmptyCommitError` before calling `git commit`
- [ ] `push` without `PUSH_ALLOWED` scope raises `PermissionDenied` before any git operation
- [ ] `create_pr` returns a `PRResult` with a valid GitHub PR URL format (mock API test)

---

### F4.4 Browser control tool (Playwright)

> **Tag:** Code tools · **Week:** 14, Days 66–67

#### Purpose

Headless browser automation for research, data extraction, form filling, and visual verification. The browser runs inside the sandbox — all network traffic is subject to the sandbox `RESTRICTED` network policy. Enables the agent to interact with web UIs it cannot scrape with simple HTTP calls.

#### Inputs

```python
BrowserInput {
    op: BrowserOp   # NAVIGATE | CLICK | TYPE | EXTRACT | SCREENSHOT | GET_TEXT | WAIT
    url: str | None             # NAVIGATE
    selector: str | None        # CLICK | TYPE | GET_TEXT
    text: str | None            # TYPE
    schema: dict | None         # EXTRACT: JSON Schema the extraction must match
    full_page: bool = False      # SCREENSHOT
    condition: str | None        # WAIT: "load" | "networkidle" | "selector:{css}" | "url:{pattern}"
    timeout_ms: int = 30000
}
```

#### Outputs

```python
BrowserResult {
    # NAVIGATE
    title: str | None
    url: str | None
    status_code: int | None

    # SCREENSHOT
    image_base64: str | None    # PNG, base64-encoded, max 1280×800

    # EXTRACT
    extracted: dict | None      # validated against input schema

    # GET_TEXT
    text: str | None

    # CLICK | TYPE | WAIT
    success: bool
    message: str
}
```

#### Browser Session Management

```python
class BrowserSession:
    """Single-use browser context per BrowserTool invocation."""

    async def __aenter__(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",           # we're already in Docker sandbox
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1280,800"
            ]
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1280, "height": 800},
            java_script_enabled=True,
            ignore_https_errors=False
        )
        self.page = await self.context.new_page()
        return self

    async def __aexit__(self, *args):
        await self.context.close()
        await self.browser.close()
        await self.playwright.stop()
```

#### Extraction via Vision Model

```python
async def extract(schema: dict) -> dict:
    """Use vision model to extract structured data from current page."""
    screenshot_bytes = await page.screenshot(type="png")
    image_b64 = base64.b64encode(screenshot_bytes).decode()

    prompt = f"""
    Extract the following information from this webpage screenshot.
    Return ONLY valid JSON matching this schema exactly:
    {json.dumps(schema, indent=2)}

    Do not include any text outside the JSON.
    """

    response = await model_router.route(TaskType.FAST).generate(
        prompt=prompt,
        images=[image_b64]  # multimodal input
    )

    return validate_against_schema(json.loads(response.text), schema)
```

#### Contracts & Invariants

- Browser runs inside sandbox with `RESTRICTED` network policy — no localhost access
- Each `BrowserTool` invocation uses a **new browser context** — no state persists between calls
- Screenshots are PNG, max 1280×800 — never larger
- `extract` validates output against provided schema before returning — raises `ExtractionError` on mismatch
- Navigation timeout: 30s (configurable) — raises `BrowserTimeoutError`
- Element selector timeout: 10s — raises `ElementNotFoundError`

#### Implementation Steps

1. Install Playwright in sandbox Docker image: `RUN playwright install chromium --with-deps`
2. Implement `BrowserSession` context manager
3. Implement `BrowserTool.navigate()` using `page.goto()` + response status
4. Implement `BrowserTool.screenshot()` → base64 PNG
5. Implement `BrowserTool.click()` with element wait
6. Implement `BrowserTool.type()` with element wait + `page.fill()`
7. Implement `BrowserTool.get_text()` using `page.inner_text()`
8. Implement `BrowserTool.extract()` using vision model + schema validation
9. Implement `BrowserTool.wait_for()` using Playwright's `page.wait_for_*` methods

#### Acceptance Criteria

- [ ] `navigate("https://example.com")` returns `{title: "Example Domain", status_code: 200}`
- [ ] `screenshot()` returns valid base64 PNG that decodes to a 1280×800 image
- [ ] Page load exceeding 30s raises `BrowserTimeoutError`
- [ ] `extract()` with a schema that has required fields raises `ExtractionError` if fields missing

---

### F4.5 Test runner + code quality tool

> **Tag:** Code tools · **Week:** 14, Days 68–70

#### Purpose

Autonomous test execution, coverage analysis, linting, and AST parsing — the complete quality feedback loop. Enables the `CodingAgent` to write code, immediately validate it, understand exactly what failed and why, and fix it — without human involvement.

#### TestRunnerTool Inputs/Outputs

```python
TestInput {
    op: TestOp      # RUN | COVERAGE | LINT | PARSE_AST
    path: str = "."
    framework: str | None   # auto-detect if None
    coverage_threshold: float = 0.70
}

TestResult {
    passed: int
    failed: int
    errors: list[TestError]
    skipped: int
    duration_ms: int
    framework: str
    exit_code: int
}

TestError {
    test_name: str
    file: str
    line: int
    message: str
    stdout: str | None
    error_type: str | None  # AssertionError | TypeError | etc.
}

CoverageReport {
    overall_pct: float
    files: list[FileCoverage]
    below_threshold: list[str]   # files below coverage_threshold
}

FileCoverage {
    file: str
    line_rate: float
    branch_rate: float
    lines_covered: int
    lines_total: int
}
```

#### Framework Detection Logic

```python
def detect_framework(path: str) -> str:
    # Check for pytest
    if any(f in files for f in ["pytest.ini", "setup.cfg", "pyproject.toml"]):
        if "[tool.pytest" in read(pyproject_toml) or "[pytest]" in read(setup_cfg):
            return "pytest"

    # Check for jest
    if "package.json" in files:
        pkg = json.loads(read("package.json"))
        if "jest" in pkg.get("devDependencies", {}) or "jest" in pkg.get("scripts", {}).values():
            return "jest"

    # Check for go test
    if "go.mod" in files:
        return "go_test"

    # Default: pytest for .py files, jest for .js/.ts files
    py_files = glob("**/*.py")
    return "pytest" if py_files else "jest"
```

#### JUnit XML Parsing

```python
def parse_junit_xml(xml_path: str) -> TestResult:
    tree = ElementTree.parse(xml_path)
    root = tree.getroot()

    errors = []
    for testcase in root.iter("testcase"):
        failure = testcase.find("failure")
        error = testcase.find("error")
        if failure is not None or error is not None:
            elem = failure if failure is not None else error
            errors.append(TestError(
                test_name=testcase.attrib.get("name"),
                file=testcase.attrib.get("classname", "").replace(".", "/") + ".py",
                line=int(elem.attrib.get("line", 0)),
                message=elem.text or "",
                error_type=elem.attrib.get("type")
            ))

    return TestResult(
        passed=int(root.attrib.get("tests", 0)) - len(errors),
        failed=len(errors),
        errors=errors,
        skipped=int(root.attrib.get("skipped", 0)),
        duration_ms=int(float(root.attrib.get("time", 0)) * 1000),
        framework="pytest",
        exit_code=1 if errors else 0
    )
```

#### ASTSummary (tree-sitter)

```python
ASTSummary {
    language: str
    functions: list[FunctionDef]
    classes: list[ClassDef]
    imports: list[Import]
    loc: int                     # lines of code
    complexity_hints: list[str]  # e.g. ["deeply nested conditionals in parse_xml:L42"]
}
```

#### Contracts & Invariants

- `TestResult` is always a structured object — raw test output never surfaced to agent
- Coverage below `coverage_threshold` (default 70%) emits `CoverageAlert` with specific files
- `lint()` uses project-local config: `.ruff.toml` or `[tool.ruff]` in `pyproject.toml`
- `ASTTool.parse()` uses `tree-sitter` — never `ast.parse()` which can execute code
- Test output captured in sandbox — test errors cannot affect the host process

#### Implementation Steps

1. Implement `TestRunnerTool.detect_framework(path) → str`
2. Implement `TestRunnerTool.run()`:
   - pytest: `pytest --tb=short --junit-xml=/tmp/results.xml {path}`
   - jest: `jest --json --outputFile=/tmp/results.json {path}`
   - go test: `go test -v -json {path}`
3. Implement `parse_junit_xml()`, `parse_jest_json()`, `parse_gotest_json()`
4. Implement `TestRunnerTool.coverage()`: `pytest --cov={path} --cov-report=json:/tmp/cov.json`
5. Implement `CodeQualityTool.lint()`: `ruff check --output-format=json` → parse `LintReport`
6. Implement `ASTTool.parse()`: `tree-sitter` parse → extract functions/classes/imports

#### Acceptance Criteria

- [ ] File with 1 passing + 1 failing test returns `TestResult {passed:1, failed:1, errors:[...]}`
- [ ] Coverage below 70% on any file produces `CoverageAlert` with the specific file names
- [ ] `ASTTool.parse()` on a 200-line Python file returns correct function and class list
- [ ] `CodeQualityTool.lint()` on a file with a known ruff violation returns correct `LintIssue`

---

### F4.6 CodingAgent — full workflow integration

> **Tag:** Agent · **Week:** 15, Days 71–72

#### Purpose

Integration feature: the `CodingAgent` that takes a coding task from natural language description to a committed, tested, PR-ready implementation. This validates that all Phase 4 tools compose correctly into a coherent autonomous engineering workflow.

#### Inputs

```python
CodingTask {
    description: str                # natural language task description
    repo_url: str | None            # optional: clone existing repo
    language: str                   # python | javascript | go | etc.
    test_requirements: str | None   # what tests should cover
    acceptance_criteria: list[str]  # what "done" looks like
    base_branch: str = "main"
    session_id: str
}
```

#### Outputs

```python
CodingResult {
    pr_url: str | None
    pr_number: int | None
    branch_name: str
    test_result: TestResult
    coverage_report: CoverageReport | None
    lint_report: LintReport
    files_changed: list[str]
    reasoning_trace: ReasoningTrace
    total_cost_usd: float
    wall_clock_seconds: float
    fix_iterations: int             # how many test-fix cycles were needed
}
```

#### Full 9-Node LangGraph Workflow

```python
# Node definitions
graph = StateGraph(AgentState)

graph.add_node("understand_task",      understand_task_node)
graph.add_node("research_codebase",    research_codebase_node)
graph.add_node("plan_implementation",  plan_implementation_node)
graph.add_node("write_code",           write_code_node)
graph.add_node("run_tests",            run_tests_node)
graph.add_node("analyze_failure",      analyze_failure_node)
graph.add_node("fix_code",             fix_code_node)
graph.add_node("lint_code",            lint_code_node)
graph.add_node("commit_and_pr",        commit_and_pr_node)
graph.add_node("report_result",        report_result_node)
graph.add_node("handle_escalation",    handle_escalation_node)

# Edge definitions
graph.add_edge("understand_task",     "research_codebase")
graph.add_edge("research_codebase",   "plan_implementation")
graph.add_edge("plan_implementation", "write_code")
graph.add_edge("write_code",          "run_tests")

graph.add_conditional_edges("run_tests", route_after_tests)
# route_after_tests:
#   exit_code == 0                     → "lint_code"
#   exit_code != 0 AND retry < 3       → "analyze_failure"
#   exit_code != 0 AND retry >= 3      → "handle_escalation"

graph.add_edge("analyze_failure",     "fix_code")
graph.add_edge("fix_code",            "run_tests")      # loop back

graph.add_conditional_edges("lint_code", route_after_lint)
# route_after_lint:
#   lint_errors == 0                   → "commit_and_pr"
#   lint_errors > 0 AND auto_fixed     → "commit_and_pr"
#   lint_errors > 0 AND not auto_fixed → "commit_and_pr" (warn only, don't block)

graph.add_edge("commit_and_pr",       "report_result")
graph.add_edge("handle_escalation",   "report_result")

graph.set_entry_point("understand_task")
graph.set_finish_point("report_result")
```

#### Node Implementations

```python
async def understand_task_node(state: AgentState) -> AgentState:
    trace = await reasoning_engine.reason(ReasoningRequest(
        question=f"Understand this coding task: {state['task'].description}",
        strategy=Strategy.REACT,
        context={"language": state["task"].language, "criteria": state["task"].acceptance_criteria}
    ))
    return {**state, "reasoning_trace": trace, "steps": state["steps"] + ["understand_task"]}

async def run_tests_node(state: AgentState) -> AgentState:
    result = await test_runner.run(TestInput(path="/workspace"))
    new_state = {**state, "tool_results": state["tool_results"] + [result]}
    if result.exit_code != 0:
        new_state["retry_count"] = state.get("retry_count", 0) + 1
        new_state["status"] = "test_failed"
    else:
        new_state["status"] = "tests_passed"
    return new_state

async def analyze_failure_node(state: AgentState) -> AgentState:
    last_result = state["tool_results"][-1]
    errors_summary = "\n".join(f"{e.test_name}: {e.message}" for e in last_result.errors)
    trace = await reasoning_engine.reason(ReasoningRequest(
        question=f"These tests failed. What went wrong and how do I fix it?\n{errors_summary}",
        strategy=Strategy.COT,
        context={"code": await file_tool.read("relevant_file.py")}
    ))
    return {**state, "reasoning_trace": trace}

async def commit_and_pr_node(state: AgentState) -> AgentState:
    branch = f"feature/{state['task'].id}/{slugify(state['task'].description[:30])}"
    await git_tool.execute(GitOp(op=GitOperation.BRANCH, name=branch))
    await git_tool.execute(GitOp(op=GitOperation.ADD))
    await git_tool.execute(GitOp(op=GitOperation.COMMIT, message=generate_commit_message(state)))
    await git_tool.execute(GitOp(op=GitOperation.PUSH, branch=branch))

    pr_body = await reasoning_engine.reason(ReasoningRequest(
        question="Write a PR description summarizing what was implemented and why",
        strategy=Strategy.COT,
        context={"task": state["task"].description, "trace": state["reasoning_trace"]}
    ))
    pr = await git_tool.execute(GitOp(
        op=GitOperation.CREATE_PR,
        title=state["task"].title,
        body=pr_body.conclusion,
        base=state["task"].base_branch
    ))
    return {**state, "result": pr.url}
```

#### Contracts & Invariants

- Agent follows: `understand → research → plan → implement → test → fix (max 3×) → commit → PR`
- Max 3 test-fix iterations before `handle_escalation` node raises `HumanEscalation`
- All code written to a **feature branch** — never directly to `main`
- `HumanEscalation` includes: task description, all `TestError` details, reasoning trace, fix attempts
- PR description is always non-empty — generated by `reasoning_engine`
- Lint errors are auto-fixed where possible (ruff `--fix`) but do not block PR creation

#### Acceptance Criteria

- [ ] Agent writes a function, tests fail first run, agent fixes and tests pass on second run
- [ ] Feature branch name follows `feature/{task_id}/{slug}` convention
- [ ] PR is created with a non-empty description generated from reasoning trace
- [ ] After 3 failed fix attempts, agent raises `HumanEscalation` with full context

---

## 7. Sandbox Architecture

```
Host machine
├── Docker Engine
│   ├── Container: ai_os_app (the main application)
│   │   └── Manages sandbox containers via Docker SDK
│   │
│   └── Container: sandbox-{session_id}  (one per session)
│       ├── Image: ai_os_sandbox:latest
│       ├── User: sandbox (uid 1000, non-root)
│       ├── Network: none | restricted | full
│       ├── CPU limit: 2 cores
│       ├── Memory limit: 2GB
│       ├── Seccomp profile: blocks dangerous syscalls
│       ├── Capabilities: drop ALL, add minimal set
│       ├── Volume: workspace-{session_id} mounted at /workspace
│       └── tmpfs: /tmp (512MB, ephemeral)
│
└── Docker Volumes
    └── workspace-{session_id}    (persisted across sandbox restarts)
        ├── project files
        ├── git repository
        └── test outputs

Sandbox Dockerfile:
FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    git curl ripgrep nodejs npm golang-go \
    && rm -rf /var/lib/apt/lists/*

RUN pip install pytest pytest-cov ruff tree-sitter playwright

RUN playwright install chromium --with-deps

RUN useradd -u 1000 -m sandbox
USER sandbox
WORKDIR /workspace
```

### Network Policies

```
NONE (default):
  - No outbound connections
  - No DNS resolution
  - Use: code execution, file operations, local testing

RESTRICTED (for research):
  - Outbound HTTPS (port 443) allowed
  - Outbound HTTP (port 80) allowed
  - DNS resolution via host resolver
  - No connections to 127.0.0.1, 10.x, 172.16-31.x, 192.168.x
  - Use: web search, browser automation, API calls

FULL (requires NETWORK_FULL scope):
  - Unrestricted outbound
  - Use: git push to remote repos, API integrations
```

---

## 8. Tool Permission Matrix

| Tool                            | Required scope                 | Default network | Harm classifier score       |
| ------------------------------- | ------------------------------ | --------------- | --------------------------- |
| `BashTool` (read-only commands) | `BASH_EXEC`                    | NONE            | 1–3                         |
| `BashTool` (writes to disk)     | `BASH_EXEC + FILESYSTEM_WRITE` | NONE            | 4–5                         |
| `FileTool.read`                 | `FILESYSTEM_READ`              | NONE            | 1                           |
| `FileTool.write`                | `FILESYSTEM_WRITE`             | NONE            | 4                           |
| `FileTool.delete`               | `FILESYSTEM_WRITE`             | NONE            | 7 (requires human approval) |
| `GitTool.clone`                 | `HTTP_GET`                     | RESTRICTED      | 2                           |
| `GitTool.commit`                | `FILESYSTEM_WRITE`             | NONE            | 5                           |
| `GitTool.push`                  | `PUSH_ALLOWED`                 | FULL            | 7 (logs + allows)           |
| `GitTool.create_pr`             | `PUSH_ALLOWED + HTTP_POST`     | FULL            | 6                           |
| `BrowserTool`                   | `WEB_SEARCH`                   | RESTRICTED      | 2                           |
| `TestRunnerTool`                | `BASH_EXEC`                    | NONE            | 2                           |
| `CodeQualityTool.lint`          | `BASH_EXEC`                    | NONE            | 1                           |
| `ASTTool.parse`                 | `FILESYSTEM_READ`              | NONE            | 1                           |

---

## 9. CodingAgent LangGraph Workflow (Extended)

```
[START]
   |
   v
[understand_task]
   | ReAct reasoning: clarify requirements, identify files, plan approach
   |
   v
[research_codebase]
   | FileTool.tree() + FileTool.read() relevant files + ASTTool.parse()
   |
   v
[plan_implementation]
   | ToT: generate 2-3 approaches → score each → select best
   |
   v
[write_code]
   | CODING model → FileTool.write() for each generated file
   |
   v
[run_tests] <──────────────────────────────────────────────┐
   | TestRunnerTool.run() + parse TestResult               │
   |                                                        │
   +── exit_code == 0 ──────────────────────────────────────|──> [lint_code]
   |                                                        │       |
   +── exit_code != 0 AND retry < 3 ──> [analyze_failure]  │       v
   |                                         |              │    [commit_and_pr]
   +── exit_code != 0 AND retry >= 3 ──────> |              │       |
         |                              [fix_code] ─────────┘       v
         v                                                      [report_result]
   [handle_escalation]                                              |
         |                                                         [END]
         v
   [report_result]
         |
        [END]

Node details:
  understand_task    : ReAct, REASONING model
  research_codebase  : FileTool.tree, FileTool.read, ASTTool.parse
  plan_implementation: ToT (2-3 approaches), REASONING model
  write_code         : CODING model + FileTool.write
  run_tests          : TestRunnerTool.run → TestResult
  analyze_failure    : CoT on TestResult.errors, REASONING model
  fix_code           : FileTool.write (patches), CODING model
  lint_code          : CodeQualityTool.lint → auto-fix if possible
  commit_and_pr      : GitTool.add + commit + push + create_pr
  handle_escalation  : raises HumanEscalation with full context
  report_result      : SharedWorkspace.write + AgentBus.publish RESULT_READY
```

---

## 10. Data Models & Schemas

### New Postgres tables (Phase 4)

```sql
-- Sandbox lifecycle tracking
CREATE TABLE sandboxes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    container_id    TEXT        NOT NULL UNIQUE,
    session_id      UUID        NOT NULL,
    network_policy  TEXT        NOT NULL DEFAULT 'none',
    status          TEXT        NOT NULL DEFAULT 'running',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    destroyed_at    TIMESTAMPTZ,
    peak_cpu_pct    FLOAT,
    peak_mem_mb     FLOAT,
    total_disk_write_mb FLOAT
);
CREATE INDEX ON sandboxes (session_id, status);

-- Git operations audit log
CREATE TABLE git_operations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    op              TEXT        NOT NULL,
    session_id      UUID        NOT NULL,
    agent_id        TEXT        NOT NULL,
    repo_url        TEXT,
    branch          TEXT,
    sha             TEXT,
    success         BOOLEAN     NOT NULL,
    error_message   TEXT,
    duration_ms     INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON git_operations (session_id, op, created_at DESC);

-- Test run results
CREATE TABLE test_runs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         TEXT        NOT NULL,
    session_id      UUID        NOT NULL,
    agent_id        TEXT        NOT NULL,
    framework       TEXT        NOT NULL,
    passed          INTEGER     NOT NULL,
    failed          INTEGER     NOT NULL,
    skipped         INTEGER     NOT NULL,
    coverage_pct    FLOAT,
    duration_ms     INTEGER     NOT NULL,
    iteration       INTEGER     NOT NULL DEFAULT 1,  -- fix iteration number
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ON test_runs (task_id, created_at DESC);

-- PR tracking
CREATE TABLE pull_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         TEXT        NOT NULL,
    session_id      UUID        NOT NULL,
    agent_id        TEXT        NOT NULL,
    pr_url          TEXT        NOT NULL,
    pr_number       INTEGER     NOT NULL,
    base_branch     TEXT        NOT NULL DEFAULT 'main',
    head_branch     TEXT        NOT NULL,
    title           TEXT        NOT NULL,
    state           TEXT        NOT NULL DEFAULT 'open',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### New API endpoints (Phase 4)

```
GET  /sandbox/{session_id}              Get sandbox status + resource usage
POST /sandbox/{session_id}/destroy      Force-destroy a sandbox

GET  /git/operations?session_id=        List git operations for session
GET  /test-runs?task_id=                List test run history for a task
GET  /pull-requests?session_id=         List PRs created in a session
```

---

## 11. Technology Stack Additions

| Component               | Purpose                                 | Why added in Phase 4                         |
| ----------------------- | --------------------------------------- | -------------------------------------------- |
| **docker** (Python SDK) | Sandbox container management            | `docker-py` SDK for container lifecycle      |
| **GitPython**           | Git operations (parsing, not execution) | Parse git output; CLI execution via BashTool |
| **playwright**          | Headless browser automation             | Research, data extraction, form automation   |
| **tree-sitter**         | AST parsing without code execution      | Safe code structure analysis                 |
| **ruff**                | Python linting                          | Fast, configurable, JSON output              |
| **pytest + pytest-cov** | Test execution + coverage               | JUnit XML output for structured parsing      |

```toml
# Add to pyproject.toml
docker = "^7.1"
gitpython = "^3.1"
playwright = "^1.46"
tree-sitter = "^0.22"
tree-sitter-python = "^0.21"
ruff = "^0.6"         # already in dev deps, move to main deps
pytest-cov = "^5.0"   # already in dev deps, move to main deps
```

---

## 12. Coding Agent Demo

At the end of Week 15, this demo must run end-to-end successfully.

### Demo task

```
POST /task
{
  "goal": "Write a Python CLI tool that fetches the current weather for a given city using the OpenWeatherMap API and displays it in a formatted table",
  "session_id": "sess_phase4_demo",
  "metadata": {
    "language": "python",
    "test_requirements": "unit tests with mocked API calls",
    "acceptance_criteria": [
      "CLI accepts city name as argument",
      "Displays temperature, humidity, wind speed in a formatted table",
      "Handles API errors gracefully with user-friendly message",
      "All tests pass with coverage >= 70%"
    ]
  }
}
```

### Expected CodingAgent execution trace

```
[understand_task]
  ReAct trace:
    Thought: This is a Python CLI tool. I need: argparse for CLI, requests/httpx for API,
             rich or tabulate for table formatting, and unit tests with mocked requests.
    Action: web_search("openweathermap current weather API endpoint")
    Observation: GET https://api.openweathermap.org/data/2.5/weather?q={city}&appid={key}
    Thought: I have enough context to implement this.

[research_codebase]
  FileTool.tree() → empty workspace (new project)
  No existing code to read

[plan_implementation]
  ToT:
    Approach 1 (score 0.85): requests + tabulate + argparse
    Approach 2 (score 0.70): httpx + rich + typer
    Approach 3 (score 0.60): urllib + manual formatting
    Selected: Approach 1

[write_code]
  FileTool.write("/workspace/weather_cli.py")      ← main implementation
  FileTool.write("/workspace/tests/test_weather.py") ← tests with mocked API

[run_tests] iteration 1
  pytest → TestResult { passed: 3, failed: 1, errors: [{
    test_name: "test_api_error_handling",
    message: "AssertionError: expected 'City not found' got 'Unknown error'"
  }]}

[analyze_failure]
  CoT:
    Step 1: The test expects "City not found" but code returns "Unknown error"
    Step 2: The API returns {"cod": "404", "message": "city not found"}
    Step 3: I need to check response["message"] not just the status code
  Conclusion: Fix the error message extraction in handle_api_error()

[fix_code]
  FileTool.write("/workspace/weather_cli.py")  ← patched error handling

[run_tests] iteration 2
  pytest → TestResult { passed: 4, failed: 0 }
  Coverage: 84% ✓

[lint_code]
  ruff check → 1 issue: "E501 line too long (85 > 79 chars)"
  ruff --fix → auto-fixed

[commit_and_pr]
  GitTool.branch("feature/task_abc/weather-cli")
  GitTool.add()
  GitTool.commit("feat: Add weather CLI tool with OpenWeatherMap integration")
  GitTool.push("origin", "feature/task_abc/weather-cli")
  GitTool.create_pr(
    title="feat: Weather CLI tool",
    body="Implements a CLI tool that fetches weather data for a given city..."
  )
  → PR URL: https://github.com/owner/repo/pull/42

[report_result]
  SharedWorkspace.write(...)
  AgentBus.publish(RESULT_READY)
```

### Expected final response

```json
{
  "pr_url": "https://github.com/owner/repo/pull/42",
  "branch_name": "feature/task_abc/weather-cli",
  "test_result": {
    "passed": 4,
    "failed": 0,
    "framework": "pytest",
    "duration_ms": 1240
  },
  "coverage_report": {
    "overall_pct": 0.84
  },
  "files_changed": ["weather_cli.py", "tests/test_weather.py"],
  "fix_iterations": 1,
  "total_cost_usd": 0.0187,
  "wall_clock_seconds": 68.4
}
```

### Phase 4 capability matrix

| Capability                                               | Status     | Notes                                     |
| -------------------------------------------------------- | ---------- | ----------------------------------------- |
| Execute code in isolated Docker sandbox                  | ✅ Yes     | Resource-limited, seccomp, non-root user  |
| Read/write files with path safety                        | ✅ Yes     | `PathSecurityError` on traversal attempts |
| Full git lifecycle (clone → branch → commit → push → PR) | ✅ Yes     | GitTool + GitHub API                      |
| Headless browser (navigate, click, extract, screenshot)  | ✅ Yes     | Playwright in sandbox                     |
| Run tests and parse structured results                   | ✅ Yes     | pytest + jest + go test                   |
| Measure code coverage                                    | ✅ Yes     | pytest-cov + threshold alerts             |
| Lint code and auto-fix                                   | ✅ Yes     | ruff with `--fix`                         |
| Parse code AST for structure analysis                    | ✅ Yes     | tree-sitter (safe, no code execution)     |
| Autonomous write → test → fix → commit loop              | ✅ Yes     | CodingAgent 9-node workflow               |
| Self-improve skills and tools                            | ⏳ Phase 6 | Self-improvement loop in Phase 6          |

---

## 13. Risk Register

| Risk                               | Level     | Description                                                                           | Mitigation                                                                                                                                             |
| ---------------------------------- | --------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Docker-in-Docker security          | 🔴 High   | Sandbox manager runs inside app container which itself is in Docker                   | Mount Docker socket to app container with read-only access. Use `--group-add docker` not `--privileged`. Alternatively, use rootless Docker or Podman. |
| Playwright inside Docker           | 🔴 High   | Chromium requires specific system libs; fails silently without them                   | Build sandbox image in CI. Validate `playwright install chromium` completes in Dockerfile. Add `playwright --version` health check.                    |
| Atomic write race condition        | 🟡 Medium | Two agents write to same file simultaneously; one `.tmp` file overwrites other        | Filename includes `{agent_id}` in tmp suffix: `{path}.{agent_id}.tmp`. Second `mv` wins (last-writer-wins), emits `ConflictReport`.                    |
| Git credential leakage             | 🟡 Medium | GitHub token injected via env var could appear in `git log`, `ps aux`, or crash dumps | Use `GIT_ASKPASS` script that reads token from secrets vault at prompt time. Never pass token as CLI arg or env var to git commands.                   |
| Test suite infinite loop           | 🟡 Medium | Agent-generated tests could loop forever inside sandbox                               | `TestRunnerTool` enforces 120s timeout via `BashTool` timeout. After timeout: `SandboxOOMError` or `BashResult {timed_out: true}`.                     |
| ruff auto-fix introduces new bugs  | 🟡 Medium | `ruff --fix` corrects style issues but could change semantics in edge cases           | Only run `ruff --fix` for safe fixes (E501, whitespace). Block auto-fix for unsafe rules (F401 unused imports might be used via `__all__`).            |
| PR body empty on reasoning failure | 🟢 Low    | If `reasoning_engine` fails, PR body would be empty                                   | Fallback: generate PR body from `DiffSummary` + task description if reasoning engine fails. Minimum: non-empty template.                               |

---

## 14. Definition of Done

Phase 4 is complete when **all ten** conditions below are true:

- [ ] All 18 acceptance criteria pass in CI (`pytest -m acceptance -k phase4`)
- [ ] Coding demo: weather CLI task completes with passing tests + open PR — end-to-end
- [ ] Security: `FileTool.read("/etc/passwd")` raises `PathSecurityError` before any exec
- [ ] Security: container running `whoami` returns `sandbox` not `root`
- [ ] Security: network request from `NONE` policy sandbox gets connection refused
- [ ] Git: full `init → branch → commit → push → PR` workflow succeeds in integration test
- [ ] Tests: 3-cycle fix loop with persistent failure raises `HumanEscalation` with full context
- [ ] Browser: `navigate + screenshot` round-trip completes and returns valid PNG
- [ ] Performance: CodingAgent for "write hello world CLI" completes in < 90s wall clock
- [ ] Coverage: all Phase 4 modules (`sandbox/`, `tools/` extensions) ≥ 80% test coverage

> When all ten conditions above are true, Phase 4 is complete and **Phase 5: Persistent Runtime** can begin.

---

_Cognitive AI OS — Phase 4 Coding Agent Environment · Detailed implementation plan_
