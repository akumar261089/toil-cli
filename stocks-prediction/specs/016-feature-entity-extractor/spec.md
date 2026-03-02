# Feature Specification: Entity Extractor

**Feature Branch**: `016-feature-entity-extractor`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: NER tool for extracting bank names and financial entities from news

## User Scenarios & Testing

### User Story 1 - Bank Name Extraction (Priority: P1)

As the pipeline, I need bank names extracted from articles so that sentiment can be attributed.

**Why this priority**: M2 maps articles to stocks for sentiment

**Independent Test**: Extract from known articles

**Acceptance Scenarios**:
1. **Given** article mentioning "ICICI Bank reports strong Q3", **When** entities extracted, **Then** return "ICICIBANK"

---

### User Story 2 - RBI/Regulatory Entity Extraction (Priority: P1)

As the pipeline, I need regulatory entity extraction so that sector-wide news is captured.

**Why this priority**: Central bank news affects entire sector

**Independent Test**: Extract RBI mentions

**Acceptance Scenarios**:
1. **Given** article about RBI policy, **When** entities extracted, **Then** include "RBI"

---

### Edge Cases

- No entities found: Return empty list
- Ambiguous names: Use context for disambiguation

## Requirements

### Functional Requirements

- **FR-001**: System MUST extract bank ticker symbols from article text
- **FR-002**: System MUST extract regulatory entities (RBI, SEBI, etc.)
- **FR-003**: System MUST handle variations in bank name mentions
- **FR-004**: System MUST return list of entities per article

### Key Entities

- **[ExtractedEntities]**: article_id, bank_symbols[], regulatory_entities[], confidence_scores[]

## Success Criteria

### Measurable Outcomes

- **SC-001**: Bank name extraction accuracy > 90% for major banks
- **SC-002**: Processing fast enough for real-time pipeline
