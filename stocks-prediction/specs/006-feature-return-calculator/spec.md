# Feature Specification: Return Calculator

**Feature Branch**: `006-feature-return-calculator`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for calculating period returns (1M, 3M)

## User Scenarios & Testing

### User Story 1 - Calculate 1-Month Return (Priority: P1)

As the pipeline, I need 1-month returns so that E5 composite scoring can include short-term momentum.

**Why this priority**: Technical composite uses 1M return as factor

**Independent Test**: Calculate return from known price series

**Acceptance Scenarios**:
1. **Given** price 100 on day 0, price 110 on day 30, **When** 1M return calculated, **Then** return 10%

---

### User Story 2 - Calculate 3-Month Return (Priority: P1)

As the pipeline, I need 3-month returns so that E3 can compute relative strength vs index.

**Why this priority**: RS calculation requires 3M stock return and 3M index return

**Independent Test**: Calculate 3M return and verify formula

**Acceptance Scenarios**:
1. **Given** 3-month price series, **When** return calculated, **Then** return percentage

---

### User Story 3 - Index Return Calculation (Priority: P1)

As the pipeline, I need index returns so that relative strength can be computed.

**Why this priority**: RS = Stock_3M_Return - Index_3M_Return

**Independent Test**: Calculate index return separately

**Acceptance Scenarios**:
1. **Given** index OHLCV series, **When** 3M return calculated, **Then** return index performance

---

### Edge Cases

- Missing data in period: Skip and calculate from available data
- Negative returns: Handle correctly as negative percentages

## Requirements

### Functional Requirements

- **FR-001**: System MUST calculate 1-month (approximately 30 calendar days) return
- **FR-002**: System MUST calculate 3-month (approximately 90 calendar days) return
- **FR-003**: System MUST calculate returns for both stocks and index
- **FR-004**: System MUST return percentage values (not decimals)
- **FR-005**: System MUST handle missing data periods gracefully

### Key Entities

- **[ReturnData]**: stock_return_1m, stock_return_3m, index_return_3m, calculation_date

## Success Criteria

### Measurable Outcomes

- **SC-001**: Return calculations match standard percentage change formula
- **SC-002**: Batch processing of 30 stocks completes under 2 seconds
- **SC-003**: Missing data returns null rather than error
