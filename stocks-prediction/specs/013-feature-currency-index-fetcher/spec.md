# Feature Specification: Currency Index Fetcher

**Feature Branch**: `013-feature-currency-index-fetcher`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for fetching DXY (Dollar Index) and change

## User Scenarios & Testing

### User Story 1 - DXY Fetch (Priority: P1)

As the pipeline, I need Dollar Index and change so that I can assess USD strength.

**Why this priority**: M1 includes DXY delta in global risk score

**Independent Test**: Fetch DXY and calculate delta

**Acceptance Scenarios**:
1. **Given** trading day, **When** DXY fetched, **Then** return current value and delta

---

### Edge Cases

- Market closed: Return last available data
- Weekend: Return Friday's closing data

## Requirements

### Functional Requirements

- **FR-001**: System MUST fetch current DXY (Dollar Index) value
- **FR-002**: System MUST calculate delta from previous close
- **FR-003**: System MUST return value and delta

### Key Entities

- **[CurrencyData]**: dxy_value, dxy_delta, fetch_timestamp

## Success Criteria

### Measurable Outcomes

- **SC-001**: DXY data accurate
- **SC-002**: Delta calculation correct
