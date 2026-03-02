# Feature Specification: Score Adjuster

**Feature Branch**: `019-feature-score-adjuster`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for adjusting technical scores based on risk overlay and sentiment

## User Scenarios & Testing

### User Story 1 - Risk Adjustment (Priority: P1)

As the pipeline, I need technical scores adjusted by global risk so that risk is managed.

**Why this priority**: M4 applies: TechnicalScore × (1 + GlobalRiskScore × Sensitivity)

**Independent Test**: Adjust with known risk score

**Acceptance Scenarios**:
1. **Given** Technical=0.8, Risk=-0.3, Sensitivity=0.5, **When** adjusted, **Then** return 0.8 × (1 - 0.15) = 0.68

---

### User Story 2 - Sentiment Adjustment (Priority: P1)

As the pipeline, I need scores adjusted by sentiment so that news impact is reflected.

**Why this priority**: M4 applies: × (1 + StockSentiment)

**Independent Test**: Adjust with known sentiment

**Acceptance Scenarios**:
1. **Given** RiskAdjusted=0.68, Sentiment=0.2, **When** final adjusted, **Then** return 0.68 × 1.2 = 0.816

---

### Edge Cases

- Extreme risk score: Clamp adjustment factor
- Missing sentiment: Use neutral (0)

## Requirements

### Functional Requirements

- **FR-001**: System MUST apply risk adjustment formula
- **FR-002**: System MUST apply sentiment adjustment
- **FR-003**: System MUST support configurable sensitivity parameter
- **FR-004**: System MUST return adjusted score per stock

### Key Entities

- **[AdjustedScore]**: stock_symbol, technical_score, risk_adjusted_score, final_adjusted_score

## Success Criteria

### Measurable Outcomes

- **SC-001**: Adjustment formula matches specification exactly
- **SC-002**: All stocks processed in single call
- **SC-003**: Processing under 1 second
