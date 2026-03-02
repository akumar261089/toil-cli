# Feature Specification: Global Market Fetcher

**Feature Branch**: `011-feature-global-market-fetcher`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for fetching overnight global market data (GIFT Nifty, S&P 500, US Bank Index)

## User Scenarios & Testing

### User Story 1 - GIFT Nifty Fetch (Priority: P1)

As the pipeline, I need GIFT Nifty overnight change so that I can assess Asia market sentiment.

**Why this priority**: M1 global signals collects for risk scoring

**Independent Test**: Fetch GIFT Nifty and verify percentage change

**Acceptance Scenarios**:
1. **Given** market open, **When** GIFT Nifty fetched, **Then** return current price and % change

---

### User Story 2 - S&P 500 Fetch (Priority: P1)

As the pipeline, I need S&P 500 overnight change so that US market sentiment is captured.

**Why this priority**: M1 includes SP500 in global risk score

**Independent Test**: Fetch S&P 500 and verify percentage

**Acceptance Scenarios**:
1. **Given** market hours (US), **When** S&P 500 fetched, **Then** return % change from previous close

---

### User Story 3 - US Bank Index Fetch (Priority: P1)

As the pipeline, I need US Bank sector performance so that global banking sentiment is captured.

**Why this priority**: M1 KBW Bank Index in risk calculation

**Independent Test**: Fetch US bank index

**Acceptance Scenarios**:
1. **Given** trading day, **When** US Bank Index fetched, **Then** return % change

---

### Edge Cases

- Market closed: Return last available data with timestamp
- API failure: Return error with retry suggestion

## Requirements

### Functional Requirements

- **FR-001**: System MUST fetch GIFT Nifty current price and % change
- **FR-002**: System MUST fetch S&P 500 % change
- **FR-003**: System MUST fetch US Bank Index (e.g., KBW Bank Index) % change
- **FR-004**: System MUST return all values as percentage change from previous close
- **FR-005**: System MUST handle market closed states gracefully
- **FR-006**: System MUST fetch data within 5 seconds total

### Key Entities

- **[GlobalMarketData]**: gift_nifty_pct, sp500_pct, us_bank_index_pct, fetch_timestamp

## Success Criteria

### Measurable Outcomes

- **SC-001**: All required indices fetched successfully
- **SC-002**: Percentage calculations accurate to 2 decimal places
- **SC-003**: Fetch completes within 5 seconds
