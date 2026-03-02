# Feature Specification: Factor Normalizer & Weighted Score Calculator

**Feature Branch**: `009-feature-factor-normalizer-weighted-score`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for normalizing technical factors and calculating composite score

## User Scenarios & Testing

### User Story 1 - Factor Normalization (Priority: P1)

As the pipeline, I need all factors normalized to 0-1 scale so that they can be combined in composite score.

**Why this priority**: E5 requires normalized inputs for weighted calculation

**Independent Test**: Normalize known factor values

**Acceptance Scenarios**:
1. **Given** RS percentile values across universe, **When** normalized, **Then** all values 0-1

---

### User Story 2 - Composite Technical Score (Priority: P1)

As the pipeline, I need weighted composite score calculated so that final ranking can be determined.

**Why this priority**: E5 formula: TechnicalScore = w1*RS + w2*Return1M + w3*TrendSlope + w4*VolatilityStability

**Independent Test**: Calculate with known weights and values

**Acceptance Scenarios**:
1. **Given** weights [0.4, 0.3, 0.2, 0.1] and factor values [0.8, 0.6, 0.7, 0.9], **When** score calculated, **Then** return weighted sum

---

### User Story 3 - Configurable Weights (Priority: P2)

As the pipeline, I need weight configuration so that strategy can be tuned.

**Why this priority**: Different market conditions may warrant different factor weightings

**Independent Test**: Change weights and verify score changes

**Acceptance Scenarios**:
1. **Given** weight config A [0.4, 0.3, 0.2, 0.1], **When** scores calculated, **Then** different from config B [0.3, 0.4, 0.2, 0.1]

---

### User Story 4 - Volatility Stability Factor (Priority: P2)

As the pipeline, I need inverse ATR normalized so that low volatility gets high score.

**Why this priority**: E5 uses inverse ATR for volatility stability

**Independent Test**: Verify inverse relationship

**Acceptance Scenarios**:
1. **Given** ATR=2.0% (low), **When** volatility stability calculated, **Then** high value
2. **Given** ATR=5.0% (high), **When** volatility stability calculated, **Then** low value

---

### Edge Cases

- All same values: Return 0.5 for all (median normalization)
- Extreme outliers: Cap at 0 and 1

## Requirements

### Functional Requirements

- **FR-001**: System MUST normalize RS percentile to 0-1 scale
- **FR-002**: System MUST normalize 1M return to 0-1 scale
- **FR-003**: System MUST normalize trend slope to 0-1 scale
- **FR-004**: System MUST calculate inverse ATR as volatility stability (0-1)
- **FR-005**: System MUST apply configurable weights to calculate composite
- **FR-006**: System MUST return sorted list (highest score first)
- **FR-007**: System MUST expose weight configuration

### Key Entities

- **[TechnicalScore]**: stock_symbol, technical_score (0.0-1.0), factor_breakdown {rs, return_1m, trend_slope, volatility_stability}

## Success Criteria

### Measurable Outcomes

- **SC-001**: Normalization uses percentile rank within universe
- **SC-002**: Composite score always between 0 and 1
- **SC-003**: Weight changes produce expected score changes
- **SC-004**: Processing completes under 1 second
