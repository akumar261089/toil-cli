<!--
Sync Impact Report:
- Version change: 0.0.0 → 1.0.0 (MAJOR - new project constitution)
- New principles added: 5 core principles derived from project architecture
- Added sections: Pipeline Architecture, Development Workflow
- Templates checked: plan-template.md, tasks-template.md (no changes needed)
-->

# NSE Banking Momentum Orchestrator Constitution

## Core Principles

### I. Tool-First Architecture (NON-NEGOTIABLE)
The LLM orchestrator MUST only perform orchestration, validation, and decision-making. All numeric computations including technical indicators (50DMA, 200DMA, RSI, ATR), returns, relative strength calculations, risk scores, and composite scoring MUST be performed by specialized tools. The LLM MUST NOT compute indicators, estimate probabilities, or perform sentiment classification directly.

Rationale: Ensures deterministic, reproducible results and separation of concerns between reasoning (LLM) and computation (tools).

### II. Deterministic Processing Standard
E1-E5 (Evening Pipeline), M1 (Global Data Fetch), M3-M5 (Risk & Portfolio) phases MUST use deterministic algorithms with no stochastic elements. Only M2 (Sentiment Analysis) MAY use ML models for natural language processing. All tool outputs MUST be reproducible given the same input data.

Rationale: Trading systems require deterministic behavior for backtesting, audit trails, and consistent decision-making.

### III. Phase-Gated Pipeline Execution
The system MUST execute in two distinct pipelines with strict ordering: Evening Pipeline (E1-E5) at 6 PM IST for structural analysis, and Morning Pipeline (M1-M5) at 8:30 AM IST for global overlay. Each phase MUST validate its outputs before proceeding to the next. Any phase failure MUST abort the pipeline with clear error reporting.

Rationale: Ensures data integrity through validation gates and time-bound execution for trading decisions.

### IV. Modular Feature Independence
Each of the 24 features MUST be designed as an independent module with clear input/output contracts. Features within parallel development groups (Infrastructure, Evening Analysis, Morning Data, Sentiment, Risk/Portfolio) MUST be developable in parallel without dependencies. Integration testing validates interactions.

Rationale: Enables parallel development, easier testing, and maintainable codebase structure.

### V. Risk-Adjusted Decision Framework
All trading decisions MUST incorporate multiple risk layers: regime classification (Bullish/Neutral/Bearish), global risk scoring (macro indicators), and sentiment adjustment. Final portfolio selection MUST enforce correlation limits, liquidity thresholds, and position sizing constraints.

Rationale: Professional risk management requires multi-factor analysis beyond simple momentum signals.

## Pipeline Architecture

### Data Integrity Requirements
- All OHLCV data MUST pass validation before downstream processing
- Data snapshot IDs MUST be immutable once created
- Corporate action adjustments MUST maintain audit trail
- Liquidity filtering MUST use configurable thresholds

### LLM Constraints (MUST NOT)
- Compute technical indicators (use indicator_calculator)
- Calculate returns or relative strength (use return_calculator, relative_strength_ranker)
- Determine market regime heuristically (use regime_classifier)
- Score news sentiment directly (use financial_sentiment_model)
- Compute risk scores or adjust scores (use risk_score_calculator, score_adjuster)

### Phase Failure Handling
- E1 failure (>10% universe invalid, missing index data): Abort pipeline
- E2 failure (insufficient history): Abort pipeline
- M1 failure (global data unavailable): Abort pipeline
- M2 failure (sentiment unavailable): Proceed with neutral sentiment

## Development Workflow

### Feature Development Order
- Sprint 1: Core Infrastructure (market_data_loader, corporate_action_adjuster, data_validator)
- Sprint 2: Evening Pipeline Analysis Tools (7 features)
- Sprint 3: Morning Data & Sentiment (6 features)
- Sprint 4: Risk & Portfolio Tools (6 features)
- Sprint 5: Orchestration (evening_pipeline_orchestrator, morning_pipeline_orchestrator)

### Parallel Development Guidelines
Features in different parallel groups MUST be developable simultaneously. Within groups, features with clear interface contracts can proceed in parallel. Mock implementations enable early integration testing.

### Testing Requirements
- Unit tests for all deterministic tools
- Integration tests for pipeline phase transitions
- Backtest validation for scoring algorithms
- Contract tests for tool input/output schemas

## Governance

### Amendment Procedure
Constitution amendments require:
1. Documented proposal with rationale
2. Impact analysis on existing features
3. Migration plan if breaking changes
4. Version bump following semantic versioning

### Versioning Policy
- MAJOR: Backward incompatible principle changes or removals
- MINOR: New principles or materially expanded guidance
- PATCH: Clarifications, wording fixes, non-semantic refinements

### Compliance Review
All new features MUST verify alignment with core principles before planning. Complex features requiring principle violations MUST document justification in Complexity Tracking section of implementation plan.

**Version**: 1.0.0 | **Ratified**: 2026-03-02 | **Last Amended**: 2026-03-02
