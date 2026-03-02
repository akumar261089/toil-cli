# Feature Specification: Correlation Matrix Generator

**Feature Branch**: `020-feature-correlation-matrix-generator`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for generating stock return correlations

## User Scenarios & Testing

### User Story 1 - Correlation Calculation (Priority: P1)

As the pipeline, I need correlations between stock returns so that M5 can filter highly correlated pairs.

**Why this priority**: M5 removes highly correlated pairs for diversification

**Independent Test**: Calculate correlation between two stocks

**Acceptance Scenarios**:
1. **Given** two stocks with similar returns, **When** correlation calculated, **Then** high positive correlation

---

### Edge Cases

- Insufficient data: Return null for that pair
- Same stock: Return 1.0

## Requirements

### Functional Requirements

- **FR-001**: System MUST calculate Pearson correlation between all stock pairs
- **FR-002**: System MUST return correlation matrix
- **FR-003**: System MUST use configurable lookback period (default 90 days)
- **FR-004**: System MUST handle insufficient data gracefully

### Key Entities

- **[CorrelationMatrix]**: matrix[stock_i][stock_j] = correlation_value, calculation_period

## Success Criteria

### Measurable Outcomes

- **SC-001**: Correlations in -1 to +1 range
- **SC-002**: Matrix diagonal = 1.0
- **SC-003**: Processing 30 stocks completes under 3 seconds
