# Feature Specification: Regime Classifier

**Feature Branch**: `005-feature-regime-classifier`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for classifying market regime (Bullish/Neutral/Bearish) based on technical signals

## User Scenarios & Testing

### User Story 1 - Bullish Regime Classification (Priority: P1)

As the pipeline, I need to classify the market as Bullish when conditions are favorable so that momentum strategy is allowed.

**Why this priority**: E2 determines if momentum strategy runs today

**Independent Test**: Test with known bullish conditions and verify classification

**Acceptance Scenarios**:
1. **Given** Price>50DMA, 50DMA slope>0, 30D return>0, **When** classified, **Then** return "Bullish"
2. **Given** Price>50DMA but 30D return negative, **When** classified, **Then** return "Neutral"

---

### User Story 2 - Bearish Regime Classification (Priority: P1)

As the pipeline, I need to identify Bearish conditions so that momentum strategy can be skipped.

**Why this priority**: Strategy should not run in Bearish markets

**Independent Test**: Test with known bearish conditions

**Acceptance Scenarios**:
1. **Given** Price<50DMA and 50DMA slope<0, **When** classified, **Then** return "Bearish"

---

### User Story 3 - Neutral Regime Classification (Priority: P1)

As the pipeline, I need to handle mixed signals so that strategy can proceed with caution.

**Why this priority**: Neutral allows reduced position sizing

**Independent Test**: Test with conflicting signals

**Acceptance Scenarios**:
1. **Given** Price>50DMA but 50DMA slope negative, **When** classified, **Then** return "Neutral"

---

### User Story 4 - Confidence Score (Priority: P2)

As the pipeline, I need a confidence metric so that I can weight the regime signal.

**Why this priority**: Confidence affects position sizing decisions

**Independent Test**: Verify confidence scales with signal strength

**Acceptance Scenarios**:
1. **Given** All 3 bullish conditions strongly met, **When** confidence calculated, **Then** high confidence (>0.8)
2. **Given** Only 1 bullish condition met, **When** confidence calculated, **Then** low confidence (<0.5)

---

### Edge Cases

- Insufficient history: Abort with clear error
- Equal to threshold: Treat as boundary case consistently

## Requirements

### Functional Requirements

- **FR-001**: System MUST classify Bullish when: Price>50DMA AND 50DMA_slope>0 AND 30D_return>0
- **FR-002**: System MUST classify Bearish when: Price<50DMA AND 50DMA_slope<0
- **FR-003**: System MUST classify Neutral for mixed signals
- **FR-004**: System MUST return momentum_allowed boolean
- **FR-005**: System MUST calculate confidence score (0.0-1.0)
- **FR-006**: System MUST abort if insufficient history (<200 days)

### Key Entities

- **[RegimeOutput]**: regime (Bullish/Neutral/Bearish), momentum_allowed (bool), regime_confidence (0.0-1.0)

## Success Criteria

### Measurable Outcomes

- **SC-001**: All rule combinations produce expected regime
- **SC-002**: Classification completes under 1 second
- **SC-003**: Insufficient history triggers abort response
