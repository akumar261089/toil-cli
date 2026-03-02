# Feature Specification: Morning Pipeline Orchestrator

**Feature Branch**: `024-feature-morning-pipeline-orchestrator`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: LLM orchestration for M1-M5 phases (8:30 AM IST)

## User Scenarios & Testing

### User Story 1 - M1 Global Market Data Execution (Priority: P1)

As the orchestrator, I need to run M1 so that overnight global signals are fetched.

**Why this priority**: M1 provides risk inputs for M3-M5

**Acceptance Scenarios**:
1. **Given** market open, **When** M1 executed, **Then** return gift_nifty_pct, sp500_pct, us_bank_pct, us10y_delta, dxy_delta

---

### User Story 2 - M2 News & Sentiment Execution (Priority: P1)

As the orchestrator, I need to run M2 so that sector and stock sentiment is analyzed.

**Why this priority**: M2 provides sentiment for M4 adjustment

**Acceptance Scenarios**:
1. **Given** news sources, **When** M2 executed, **Then** return sector_sentiment_score, stock_sentiment{}

---

### User Story 3 - M3 Global Risk Score Execution (Priority: P1)

As the orchestrator, I need to run M3 so that unified risk score is calculated.

**Why this priority**: M3 produces risk score for M4

**Acceptance Scenarios**:
1. **Given** M1 data, **When** M3 executed, **Then** return global_risk_score, risk_bias

---

### User Story 4 - M4 Score Adjustment Execution (Priority: P1)

As the orchestrator, I need to run M4 so that technical scores are adjusted by risk and sentiment.

**Why this priority**: M4 produces adjusted_candidates for M5

**Acceptance Scenarios**:
1. **Given** technical_candidates, risk_score, sentiment, **When** M4 executed, **Then** return adjusted_candidates with final scores

---

### User Story 5 - M5 Portfolio Risk Filtering Execution (Priority: P1)

As the orchestrator, I need to run M5 so that final shortlist is generated.

**Why this priority**: M5 produces final_shortlist

**Acceptance Scenarios**:
1. **Given** adjusted_candidates, **When** M5 executed, **Then** return final_shortlist (max 3-5 stocks)

---

### User Story 6 - Final Output Generation (Priority: P1)

As the orchestrator, I need to generate final output so that strategy can be executed.

**Why this priority**: Final output includes all signals for trading

**Acceptance Scenarios**:
1. **Given** pipeline complete, **When** output generated, **Then** return final_shortlist, regime, risk_bias, strategy_version

---

### Edge Cases

- M1 failure: Abort pipeline
- M2 failure: Proceed with neutral sentiment
- Empty final shortlist: Log warning, return empty

## Requirements

### Functional Requirements

- **FR-001**: System MUST execute M1: Global Market Data Collection
- **FR-002**: System MUST execute M2: News & Sentiment Processing
- **FR-003**: System MUST execute M3: Global Risk Score Calculation
- **FR-004**: System MUST execute M4: Score Adjustment
- **FR-005**: System MUST execute M5: Portfolio Risk Filtering
- **FR-006**: System MUST merge E5 technical candidates with M4 adjustment
- **FR-007**: System MUST generate final output schema
- **FR-008**: System MUST log all decisions and reasoning

### Key Entities

- **[MorningPipelineOutput]**: final_shortlist[], regime, risk_bias, strategy_version, execution_log[]

## Success Criteria

### Measurable Outcomes

- **SC-001**: All 5 phases execute in sequence
- **SC-002**: E5 technical candidates properly merged with M4 adjustments
- **SC-003**: Final shortlist respects max portfolio size
- **SC-004**: Execution log captures all decisions
- **SC-005**: Pipeline completes within morning time window
