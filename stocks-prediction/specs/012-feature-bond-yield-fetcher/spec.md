# Feature Specification: Bond Yield Fetcher

**Feature Branch**: `012-feature-bond-yield-fetcher`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for fetching US 10-year Treasury yield and delta

## User Scenarios & Testing

### User Story 1 - US 10Y Yield Fetch (Priority: P1)

As the pipeline, I need US 10-year Treasury yield and change so that I can assess interest rate risk.

**Why this priority**: M1 includes US10Y delta in global risk score

**Independent Test**: Fetch yield and calculate delta

**Acceptance Scenarios**:
1. **Given** trading day, **When** 10Y yield fetched, **Then** return current yield and delta from previous close

---

### Edge Cases

- Market closed: Return last available data
- Data delayed: Indicate data freshness

## Requirements

### Functional Requirements

- **FR-001**: System MUST fetch current US 10-year Treasury yield
- **FR-002**: System MUST calculate delta from previous close
- **FR-003**: System MUST return yield in basis points and delta in bps
- **FR-004**: System MUST handle market closed states

### Key Entities

- **[BondYieldData]**: us10y_yield, us10y_delta_bps, fetch_timestamp

## Success Criteria

### Measurable Outcomes

- **SC-001**: Yield data matches primary source (Treasury.gov or equivalent)
- **SC-002**: Delta calculation accurate
- **SC-003**: Fetch completes under 2 seconds
