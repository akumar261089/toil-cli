# Feature Specification: Liquidity Filter

**Feature Branch**: `010-feature-liquidity-filter`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for filtering stocks by liquidity threshold

## User Scenarios & Testing

### User Story 1 - Liquidity Threshold Filter (Priority: P1)

As the pipeline, I need to remove illiquid stocks so that the strategy only trades liquid securities.

**Why this priority**: E1 removes stocks below liquidity threshold

**Independent Test**: Filter known liquid and illiquid stocks

**Acceptance Scenarios**:
1. **Given** average daily volume 1M, threshold 500K, **When** filtered, **Then** stock passes
2. **Given** average daily volume 100K, threshold 500K, **When** filtered, **Then** stock removed

---

### User Story 2 - Liquidity Calculation (Priority: P1)

As the pipeline, I need average daily volume calculated so that liquidity can be assessed.

**Why this priority**: Liquidity is measured by ADV

**Independent Test**: Calculate ADV from volume series

**Acceptance Scenarios**:
1. **Given** 20 days of volume [1M, 1.1M, 0.9M, ...], **When** ADV calculated, **Then** return average

---

### Edge Cases

- No volume data: Remove from universe
- Single day volume: Use that as ADV

## Requirements

### Functional Requirements

- **FR-001**: System MUST calculate average daily volume (ADV) over lookback period
- **FR-002**: System MUST filter stocks where ADV >= configured threshold
- **FR-003**: System MUST support configurable threshold
- **FR-004**: System MUST return filtered list with liquidity metrics

### Key Entities

- **[LiquidityResult]**: stock_symbol, average_daily_volume, meets_threshold (bool)

## Success Criteria

### Measurable Outcomes

- **SC-001**: ADV calculation correct across 20-day window
- **SC-002**: Threshold filtering accurate
- **SC-003**: Processing completes under 1 second for 30 stocks
