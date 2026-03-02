# Feature Specification: Corporate Action Adjuster

**Feature Branch**: `002-feature-corporate-action-adjuster`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for applying corporate actions to historical prices

## User Scenarios & Testing

### User Story 1 - Apply Stock Splits (Priority: P1)

As the pipeline, I need historical prices adjusted for stock splits so that return calculations are accurate.

**Why this priority**: Unadjusted prices produce incorrect returns; split adjustment is fundamental

**Independent Test**: Apply split to known historical price and verify adjusted value

**Acceptance Scenarios**:
1. **Given** 10:1 split on 2023-01-15, **When** price of 1500 on 2023-01-10, **Then** adjusted price should be 150

---

### User Story 2 - Apply Dividends (Priority: P1)

As the pipeline, I need dividends accounted for in adjusted prices so that total return calculations are accurate.

**Why this priority**: Dividend adjustments affect price continuity

**Independent Test**: Apply dividend to price series and verify adjustment

**Acceptance Scenarios**:
1. **Given** ₹10 dividend on ex-date, **When** pre-dividend price is 500, **Then** historical prices adjusted down

---

### User Story 3 - Batch Processing (Priority: P2)

As the pipeline, I need to process multiple stocks efficiently so that the evening pipeline completes in time.

**Why this priority**: E1 phase must process entire universe quickly

**Independent Test**: Process 30 stocks and verify all adjusted

**Acceptance Scenarios**:
1. **Given** list of 30 banking stocks, **When** batch processed, **Then** all return adjusted prices

---

### Edge Cases

- Multiple corporate actions on same date: Apply all sequentially
- Future-dated splits: Skip until effective
- Missing corporate action data: Log warning, continue with unadjusted

## Requirements

### Functional Requirements

- **FR-001**: System MUST apply stock split adjustments to historical prices
- **FR-002**: System MUST apply dividend adjustments to historical prices
- **FR-003**: System MUST handle multiple corporate actions on same date
- **FR-004**: System MUST maintain data integrity (no negative prices after adjustment)
- **FR-005**: System MUST provide audit trail of adjustments applied

### Key Entities

- **[CorporateAction]**: type (SPLIT/DIVIDEND), symbol, ex_date, adjustment_factor
- **[AdjustedPrice]**: original_price, adjusted_price, adjustment_applied, action_id

## Success Criteria

### Measurable Outcomes

- **SC-001**: All corporate actions from past 2 years applied correctly
- **SC-002**: No negative prices after adjustment
- **SC-003**: Batch processing of 30 stocks completes under 5 seconds
