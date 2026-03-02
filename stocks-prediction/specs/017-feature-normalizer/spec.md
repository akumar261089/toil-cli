# Feature Specification: Normalizer

**Feature Branch**: `017-feature-normalizer`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: Tool for normalizing inputs to -1 to +1 scale

## User Scenarios & Testing

### User Story 1 - Normalize to -1 to +1 (Priority: P1)

As the pipeline, I need all global risk inputs normalized so that they can be combined.

**Why this priority**: M3 normalizes GIFT, SP500, US Banks, Yield, DXY to same scale

**Independent Test**: Normalize known values

**Acceptance Scenarios**:
1. **Given** GIFT Nifty change +1%, **When** normalized, **Then** return positive value in -1 to +1 range
2. **Given** GIFT Nifty change -2%, **When** normalized, **Then** return negative value

---

### Edge Cases

- Extreme values: Clamp to -1 or +1
- Zero change: Return 0

## Requirements

### Functional Requirements

- **FR-001**: System MUST normalize percentage changes to -1 to +1 scale
- **FR-002**: System MUST handle extreme values (clamp to -1/+1)
- **FR-003**: System MUST preserve sign (positive market = positive normalized)

### Key Entities

- **[NormalizedInputs]**: gift_normalized, sp500_normalized, us_banks_normalized, yield_normalized, dxy_normalized

## Success Criteria

### Measurable Outcomes

- **SC-001**: All outputs in -1 to +1 range
- **SC-002**: Extreme values clamped appropriately
