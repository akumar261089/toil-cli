# Phase 4 Implementation Plan with Status Tracking

## Overview
This document tracks the implementation of Phase 4: Coding Agent Environment, which provides the system with hands-on coding capabilities through an isolated Docker sandbox.

## Status Tracking Table

| Component | Task | Status | Owner | Notes |
|-----------|------|--------|-------|-------|
| **SandboxInfrastructure** | | | | |
| SandboxManager | Create Docker container lifecycle management | completed | | |
| | Implement sandbox creation with resource limits | completed | |
| | Implement sandbox execution (exec commands) | completed | | |
| | Implement sandbox destruction | completed | | |
| | Implement SessionWorkspace (Docker volume management) | completed | | |
| | Implement SandboxResourceMonitor | completed | | |
| | Write seccomp.json profile | completed | | |
| | Build sandbox Docker image | completed | | |
| **BashTool (Sandboxed)** | | | | |
| | Replace host-based BashTool with sandbox version | completed | | |
| | Implement execute() with streaming output | completed | | |
| | Add command preprocessing and validation | completed | | |
| | Implement timeout handling with SIGKILL | completed | | |
| **FileTool (Sandboxed)** | | | | |
|  | | Replace host-based FileTool with sandbox version | completed | | |
|  | | Implement path validation (no traversal) | completed | | |
|  | | Implement read() via BashTool cat | completed | | |
|  | | Implement write() with atomic write pattern | completed | | |
|  | | Implement search() using ripgrep | completed | | |
|  | | Implement tree() using find command | completed | | |
| **GitTool** | | | | |
| | | Implement GitTool wrapper (using BashTool for git CLI) | completed | | |
| | | Implement init, clone, status, log operations | completed | | |
| | | Implement branch, add, commit, diff operations | completed | | |
| | | Implement push with PUSH_ALLOWED scope check | completed | | |
| | | Implement create_pr via GitHub API | completed | | |
| | | Implement DiffFormatter | completed | | |
| **BrowserTool** | | | | |
| | | Install Playwright in sandbox Docker image | completed | | |
| | | Implement BrowserTool with Playwright async API | completed | | |
| | | Implement navigate, screenshot, click, type | completed | | |
| | | Implement extract using vision model | completed | | |
| | | Implement get_text and wait_for operations | completed | | |
| **TestRunnerTool** | | | | |
 | | | Implement framework auto-detection (pytest/jest/go) | completed | | |
| | | Implement run() with JUnit/XML/JSON parsing | completed | | |
| | | Implement coverage() with pytest-cov | completed | | |
| **CodeQualityTool** | | | | |
| | | Implement lint() using ruff | completed | | |
| **ASTTool** | | | | |
| | | Implement parse() using tree-sitter | completed | | |
| | | Implement find_function() and get_dependencies() | completed | | |
| **CodingAgent (Extended)** | | | | |
| | | Replace Phase 3 stub with 9-node LangGraph workflow | completed | | |
| | | Implement understand_task node (ReAct reasoning) | completed | | |
| | | Implement research_codebase node (FileTool + ASTTool) | completed | | |
| | | Implement plan_implementation node (ToT strategy) | completed | | |
| | | Implement write_code node (CODING model + FileTool.write) | completed | | |
| | | Implement run_tests node (TestRunnerTool) | completed | | |
| | | Implement analyze_failure node (CoT on errors) | completed | | |
| | | Implement fix_code node (FileTool.write patches) | completed | | |
| | | Implement lint_code node (CodeQualityTool with auto-fix) | completed | | |
| | | Implement commit_and_pr node (GitTool operations) | completed | | |
| | | Implement report_result node (SharedWorkspace + AgentBus) | completed | | |
| | | Implement handle_escalation node (HumanEscalation) | completed | | |
| **Integration & Testing** | | | | |
| | | End-to-end integration test (fibonacci function) | in_progress | | |
| | | Bug fix integration test (utils.py) | completed | | |
| | | Security test (path traversal attempt) | Not Started | | |
| | | Browser timeout edge case test | Not Started | | |
| | | Git push failure edge case test | Not Started | | |
| | | Budget limit test (AgentMonitor hard stop) | Not Started | | |
| | | Demo: Weather CLI tool implementation | Not Started | | |
| | | Run all 18 acceptance tests | Not Started | | |
| | | Security audit for sandbox escape | Not Started | | |
| | | Performance benchmark (< 90s for hello world CLI) | Not Started | | |
| | | Test coverage check (≥ 80% for Phase 4 modules) | Not Started | | |

## Weekly Breakdown

### Week 12: Secure sandbox + terminal + filesystem (Days 56-60)
- [x] Sandbox Docker image + SandboxManager
- [x] Resource monitor + sandbox lifecycle
- [x] BashTool (sandboxed)
- [x] FileTool (sandboxed)

### Week 13: Git workflow tool (Days 61-65)
- [x] GitTool foundation — init, clone, status
- [x] Branch + staging + commit
- [x] Push + PR creation
- [x] DiffFormatter + full git integration test

### Week 14: Browser control + test runner (Days 66-70)
- [x] BrowserTool — Playwright setup
- [x] BrowserTool — interaction + extraction
- [x] TestRunnerTool
- [x] CodeQualityTool + ASTTool

### Week 15: Full CodingAgent integration + demo (Days 71-75)
- [] CodingAgent workflow extension (9-node LangGraph)
- [-] End-to-end integration + edge cases
- [ ] Demo + acceptance tests

## Dependencies
1. Phase 3 must be completed and all acceptance tests passing
2. Docker must be available in the environment
3. Required Python packages: docker, gitpython, playwright, tree-sitter, ruff, pytest, pytest-cov
4. Node.js, npm, golang-go must be installable in sandbox image
5. Redis must be running for session tracking and checkpoints

## Definition of Done
Phase 4 is complete when all of the following are true:
- [ ] All 18 acceptance tests pass (`pytest -m acceptance -k phase4`)
- [ ] Coding demo completes with passing tests + open PR
- [ ] Security validations pass:
  - `FileTool.read("/etc/passwd")` raises `PathSecurityError` before execution
  - Container running `whoami` returns `sandbox` not `root`
  - Network request from `NONE` policy sandbox gets connection refused
- [ ] Git workflow succeeds: `init → branch → commit → push → PR` in integration test
- [ ] 3-cycle fix loop with persistent failure raises `HumanEscalation` with full context
- [ ] Browser automation: `navigate + screenshot` returns valid PNG
- [ ] Performance: CodingAgent for "write hello world CLI" completes in < 90s wall clock
- [ ] Test coverage: all Phase 4 modules ≥ 80%

## Risks and Mitigations
1. **Docker-in-Docker security**: Mount Docker socket with read-only access or use rootless Docker
2. **Playwright inside Docker**: Validate `playwright install chromium` completes in Dockerfile CI
3. **Atomic write race condition**: Use `{path}.{agent_id}.tmp` for temporary files
4. **Git credential leakage**: Use `GIT_ASKPASS` script reading from secrets vault
5. **Test suite infinite loop**: `TestRunnerTool` enforces 120s timeout via `BashTool`
6. **ruff auto-fix bugs**: Only run `ruff --fix` for safe rules (E501, whitespace)
7. **PR body empty**: Fallback to generate PR body from `DiffSummary` + task description
