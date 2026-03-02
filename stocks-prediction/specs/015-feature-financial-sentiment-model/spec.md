# Feature Specification: Financial Sentiment Model

**Feature Branch**: `015-feature-financial-sentiment-model`  
**Created**: 2026-03-01  
**Status**: Draft  
**Input**: ML model for scoring financial news sentiment (FinBERT-style)

## User Scenarios & Testing

### User Story 1 - Article Sentiment Scoring (Priority: P1)

As the pipeline, I need sentiment scores for news articles so that I can assess positive/negative bias.

**Why this priority**: M2 applies sentiment scoring to each article

**Independent Test**: Score known positive/negative articles

**Acceptance Scenarios**:
1. **Given** positive earnings article, **When** scored, **Then** return positive score (>0)
2. **Given** negative regulatory news, **When** scored, **Then** return negative score (<0)

---

### User Story 2 - Sector-Level Sentiment (Priority: P1)

As the pipeline, I need aggregated sector sentiment so that M4 can adjust scores.

**Why this priority**: M2 outputs sector_sentiment_score for score adjustment

**Independent Test**: Aggregate multiple articles into sector score

**Acceptance Scenarios**:
1. **Given** 10 articles with average positive sentiment, **When** sector score calculated, **Then** return positive value

---

### User Story 3 - Stock-Level Sentiment (Priority: P1)

As the pipeline, I need per-stock sentiment scores so that individual positions can be adjusted.

**Why this priority**: M2 outputs stock_sentiment map for M4 adjustment

**Independent Test**: Aggregate articles per stock

**Acceptance Scenarios**:
1. **Given** 3 articles about ICICIBANK, **When** stock sentiment calculated, **Then** return ICICIBANK score

---

### Edge Cases

- No articles for stock: Return neutral (0)
- Conflicting sentiments: Average the scores

## Requirements

### Functional Requirements

- **FR-001**: System MUST use financial-domain NLP model for sentiment
- **FR-002**: System MUST score each article on -1 to +1 scale
- **FR-003**: System MUST aggregate to sector-level sentiment score
- **FR-004**: System MUST aggregate to stock-level sentiment scores
- **FR-005**: System MUST handle articles with no identifiable sentiment
- **FR-006**: Model inference should complete within 30 seconds for 50 articles

### Key Entities

- **[SentimentOutput]**: sector_sentiment_score (-1 to +1), stock_sentiment {symbol: score}

## Success Criteria

### Measurable Outcomes

- **SC-001**: Sentiment scores correlate with article tone
- **SC-002**: Sector aggregation reasonable across diverse articles
- **SC-003**: Stock attribution accurate for well-known bank names
- **SC-004**: Processing time acceptable for morning pipeline timing
