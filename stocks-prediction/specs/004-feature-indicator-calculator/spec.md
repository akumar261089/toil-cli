# Feature Specification: Indicator Calculator

**Feature Branch**: `004-feature-indicator-calculator`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for computing technical indicators (50DMA, 200DMA, RSI, ATR, etc.)

## User Scenarios & Testing

### User Story 1 - Moving Average Calculation (Priority: P1)

As the pipeline, I need 50-day and 200-day moving averages calculated so that regime classification works.

**Why this priority**: E2 regime classifier depends on DMA values

**Independent Test**: Calculate 50DMA on known price series and verify result

**Acceptance Scenarios**:
1. **Given** 50 days of price data, **When** 50DMA calculated, **Then** return average of all 50
2. **Given** <50 days available, **When** 50DMA requested, **Then** return null/insufficient

---

### User Story 2 - DMA Slope Calculation (Priority: P1)

As the pipeline, I need the slope of 50DMA so that regime classification can determine trend direction.

**Why this priority**: Bullish regime requires positive 50DMA slope

**Independent Test**: Calculate slope on trending data and verify sign

**Acceptance Scenarios**:
1. **Given** consistently rising prices, **When** 50DMA slope calculated, **Then** positive value
2. **Given** falling prices, **When** slope calculated, **Then** negative value

---

### User Story 3 - RSI Calculation (Priority: P1)

As the pipeline, I need RSI(14) calculated so that momentum confirmation can filter overbought stocks.

**Why this priority**: E4 validates RSI between 55-70 for momentum stocks

**Independent Test**: Calculate RSI on known data and verify standard formula

**Acceptance Scenarios**:
1. **Given** 14+ periods of data, **When** RSI(14) calculated, **Then** value 0-100

---

### User Story 4 - ATR Volatility (Priority: P2)

As the pipeline, I need ATR (Average True Range) calculated so that I can assess volatility stability.

**Why this priority**: E5 uses inverse ATR for volatility stability factor

**Independent Test**: Calculate ATR on known high/low/close data

**Acceptance Scenarios**:
1. **Given** high, low, close series, **When** ATR calculated, **Then** return average true range

---

### User Story 5 - Volume MA (Priority: P2)

As the pipeline, I need volume moving average so that E4 can verify volume stability.

**Why this priority**: Momentum confirmation requires stable/increasing volume

**Independent Test**: Calculate volume MA and verify against known values

**Acceptance Scenarios**:
1. **Given** volume time series, **When** volume MA calculated, **Then** return average

---

### Edge Cases

- Insufficient data: Return null values with clear indication
- Flat price series: Return zero slope
- Division by zero: Handle gracefully with error

## Requirements

### Functional Requirements

- **FR-001**: System MUST calculate 50-day simple moving average (50DMA)
- **FR-002**: System MUST calculate 200-day simple moving average (200DMA)
- **FR-003**: System MUST calculate DMA slope (rate of change)
- **FR-004**: System MUST calculate RSI(14) using standard Wilder smoothing
- **FR-005**: System MUST calculate ATR using standard formula
- **FR-006**: System MUST calculate volume moving average
- **FR-007**: System MUST handle insufficient data gracefully (return null)

### Key Entities

- **[TechnicalIndicators]**: dma50, dma200, dma50_slope, rsi14, atr, volume_ma, return_1m, return_3m

## Success Criteria

### Measurable Outcomes

- **SC-001**: All indicator calculations match standard financial formulas
- **SC-002**: Processing 30 stocks completes under 3 seconds
- **SC-003**: Insufficient data returns clear null/insufficient error
