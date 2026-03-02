# Feature Specification: Risk Score Calculator

**Feature Branch**: `018-feature-risk-score-calculator`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for calculating unified global risk score

## User Scenarios & Testing

### User Story 1 - Risk Score Calculation (Priority: P1)

As the pipeline, I need weighted global risk score so that M4 can adjust technical scores.

**Why this priority**: M3 computes: GlobalRiskScore = w1*Gift + w2*SP500 + w3*US_Banks + w4*YieldDelta + w5*DXY

**Independent Test**: Calculate with known weights and values

**Acceptance Scenarios**:
1. **Given** all positive signals, **When** risk score calculated, **Then** positive value
2. **Given** risk-off signals, **When** risk score calculated, **Then** negative value

---

### User Story 2 - Risk Bias Classification (Priority: P2)

As the pipeline, I need human-readable risk bias so that final output is interpretable.

**Why this priority**: M3 outputs risk_bias (Mild Risk-Off, Strong Risk-Off, etc.)

**Independent Test**: Map score to bias label

**Acceptance Scenarios**:
1. **Given** score -0.3, **When** bias classified, **Then** "Mild Risk-Off"
2. **Given** score -0.7, **When** bias classified, **Then** "Strong Risk-Off"

---

### Edge Cases

- Score exactly 0: Return "Neutral"
- Equal to boundary: Use consistent treatment

## Requirements

### Functional Requirements

- **FR-001**: System MUST calculate weighted sum of normalized inputs
- **FR-002**: System MUST apply configurable weights
- **FR-003**: System MUST classify risk bias from score
- **FR-004**: System MUST return risk_bias string and risk_score value

### Key Entities

- **[RiskScoreOutput]**: global_risk_score (-1 to +1), risk_bias (string)

## Success Criteria

### Measurable Outcomes

- **SC-001**: Score calculation matches formula exactly
- **SC-002**: Bias classification thresholds configurable
- **SC-003**: Processing under 1 second
