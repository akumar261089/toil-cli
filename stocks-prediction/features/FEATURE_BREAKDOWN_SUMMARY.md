# Feature Breakdown Summary Report

## Project: NSE Banking Momentum Orchestrator

**Date**: 2026-03-01  
**Source**: Idea.md (632 lines)

---

## Feature Files Created: 24 Total

### Phase Group 1: Data Infrastructure (Evening Pipeline Foundation)
| # | Feature File | Priority | Description |
|---|-------------|----------|-------------|
| 001 | `001-feature-market-data-loader.md` | P1 | Core utility for loading NSE Banking OHLCV data |
| 002 | `002-feature-corporate-action-adjuster.md` | P1 | Apply stock splits and dividends to historical prices |
| 003 | `003-feature-data-validator.md` | P1 | Validate OHLCV data integrity |

### Phase Group 2: Evening Pipeline (E1-E5)
| # | Feature File | Priority | Description |
|---|-------------|----------|-------------|
| 004 | `004-feature-indicator-calculator.md` | P1 | Technical indicators (50DMA, 200DMA, RSI, ATR) |
| 005 | `005-feature-regime-classifier.md` | P1 | Classify Bullish/Neutral/Bearish regime |
| 006 | `006-feature-return-calculator.md` | P1 | Calculate 1M and 3M period returns |
| 007 | `007-feature-relative-strength-ranker.md` | P1 | RS ranking and top 30% selection |
| 008 | `008-feature-trend-validator.md` | P1 | Validate momentum continuation signals |
| 009 | `009-feature-factor-normalizer-weighted-score.md` | P1 | Normalize factors and calculate composite score |
| 010 | `010-feature-liquidity-filter.md` | P1 | Filter stocks by liquidity threshold |

### Phase Group 3: Morning Pipeline Data (M1)
| # | Feature File | Priority | Description |
|---|-------------|----------|-------------|
| 011 | `011-feature-global-market-fetcher.md` | P1 | Fetch GIFT Nifty, S&P 500, US Bank Index |
| 012 | `012-feature-bond-yield-fetcher.md` | P1 | Fetch US 10Y Treasury yield and delta |
| 013 | `013-feature-currency-index-fetcher.md` | P1 | Fetch DXY and delta |

### Phase Group 4: Morning Pipeline Sentiment (M2)
| # | Feature File | Priority | Description |
|---|-------------|----------|-------------|
| 014 | `014-feature-news-scraper.md` | P1 | Scrape banking news articles |
| 015 | `015-feature-financial-sentiment-model.md` | P1 | ML model for sentiment scoring (FinBERT-style) |
| 016 | `016-feature-entity-extractor.md` | P1 | NER for bank names and regulatory entities |

### Phase Group 5: Morning Pipeline Risk & Portfolio (M3-M5)
| # | Feature File | Priority | Description |
|---|-------------|----------|-------------|
| 017 | `017-feature-normalizer.md` | P1 | Normalize inputs to -1 to +1 scale |
| 018 | `018-feature-risk-score-calculator.md` | P1 | Calculate unified global risk score |
| 019 | `019-feature-score-adjuster.md` | P1 | Adjust technical scores by risk and sentiment |
| 020 | `020-feature-correlation-matrix-generator.md` | P1 | Generate stock return correlations |
| 021 | `021-feature-ranking-engine.md` | P1 | Final ranking and selection |
| 022 | `022-feature-liquidity-validator-portfolio.md` | P1 | Validate portfolio-level liquidity |

### Phase Group 6: Orchestration
| # | Feature File | Priority | Description |
|---|-------------|----------|-------------|
| 023 | `023-feature-evening-pipeline-orchestrator.md` | P1 | LLM orchestration for E1-E5 (6 PM IST) |
| 024 | `024-feature-morning-pipeline-orchestrator.md` | P1 | LLM orchestration for M1-M5 (8:30 AM IST) |

---

## Parallel Development Phases

### CAN BE DEVELOPED IN PARALLEL (No Dependencies)

#### Parallel Group A: Core Infrastructure (3 features)
- `001-feature-market-data-loader`
- `002-feature-corporate-action-adjuster`
- `003-feature-data-validator`

**Rationale**: These are independent utilities that can be developed simultaneously. They form the foundation but don't depend on each other.

#### Parallel Group B: Evening Pipeline Analysis Tools (7 features)
- `004-feature-indicator-calculator`
- `005-feature-regime-classifier`
- `006-feature-return-calculator`
- `007-feature-relative-strength-ranker`
- `008-feature-trend-validator`
- `009-feature-factor-normalizer-weighted-score`
- `010-feature-liquidity-filter`

**Rationale**: Each tool performs distinct calculations. Can be developed independently, integrated later.

#### Parallel Group C: Morning Data Fetch (3 features)
- `011-feature-global-market-fetcher`
- `012-feature-bond-yield-fetcher`
- `013-feature-currency-index-fetcher`

**Rationale**: Independent API calls to different data sources. No dependencies between them.

#### Parallel Group D: Morning Sentiment Analysis (3 features)
- `014-feature-news-scraper`
- `015-feature-financial-sentiment-model`
- `016-feature-entity-extractor`

**Rationale**: Can be developed independently. Scraper provides input to sentiment model and entity extractor, but interfaces can be mocked.

#### Parallel Group E: Risk & Portfolio Tools (6 features)
- `017-feature-normalizer`
- `018-feature-risk-score-calculator`
- `019-feature-score-adjuster`
- `020-feature-correlation-matrix-generator`
- `021-feature-ranking-engine`
- `022-feature-liquidity-validator-portfolio`

**Rationale**: These form the final portfolio construction layer. Can be developed in parallel with clear interface contracts.

---

## Sequential Dependencies (Must Build After)

### Must Build After Group A:
- **Evening Pipeline Orchestrator** (`023`) - depends on all E1-E5 tools

### Must Build After M1, M2, Group E:
- **Morning Pipeline Orchestrator** (`024`) - depends on all morning pipeline tools

---

## Suggested Development Order

### Sprint 1: Infrastructure (Week 1-2)
- **Can Run in Parallel**: Group A (3 features)
- **Test After**: Mock data, unit tests

### Sprint 2: Evening Pipeline (Week 2-3)
- **Can Run in Parallel**: Group B (7 features)
- **Test After**: Integration tests with market data

### Sprint 3: Morning Data & Sentiment (Week 3-4)
- **Can Run in Parallel**: Group C (3 features) + Group D (3 features)
- **Test After**: API integration tests

### Sprint 4: Risk & Portfolio (Week 4-5)
- **Can Run in Parallel**: Group E (6 features)
- **Test After**: Backtest validation

### Sprint 5: Orchestration (Week 5-6)
- Build `023` and `024`
- End-to-end pipeline tests

---

## Files Modified/Created

```
features/
├── 001-feature-market-data-loader.md
├── 002-feature-corporate-action-adjuster.md
├── 003-feature-data-validator.md
├── 004-feature-indicator-calculator.md
├── 005-feature-regime-classifier.md
├── 006-feature-return-calculator.md
├── 007-feature-relative-strength-ranker.md
├── 008-feature-trend-validator.md
├── 009-feature-factor-normalizer-weighted-score.md
├── 010-feature-liquidity-filter.md
├── 011-feature-global-market-fetcher.md
├── 012-feature-bond-yield-fetcher.md
├── 013-feature-currency-index-fetcher.md
├── 014-feature-news-scraper.md
├── 015-feature-financial-sentiment-model.md
├── 016-feature-entity-extractor.md
├── 017-feature-normalizer.md
├── 018-feature-risk-score-calculator.md
├── 019-feature-score-adjuster.md
├── 020-feature-correlation-matrix-generator.md
├── 021-feature-ranking-engine.md
├── 022-feature-liquidity-validator-portfolio.md
├── 023-feature-evening-pipeline-orchestrator.md
├── 024-feature-morning-pipeline-orchestrator.md
└── FEATURE_BREAKDOWN_SUMMARY.md (this file)
```

---

## Key Architectural Rules (from Idea.md)

1. **LLM orchestrates, never computes**: All numeric work done by tools
2. **Deterministic processing for E1-E5, M1, M3-M5**: No ML models needed
3. **ML required only for M2**: Financial sentiment model (FinBERT-style)
4. **Evening Pipeline runs 6 PM IST**: Structural engine
5. **Morning Pipeline runs 8:30 AM IST**: Global overlay

---

## Summary Statistics

| Metric | Value |
|--------|-------|
| Total Features | 24 |
| Parallel Groups | 5 |
| Max Parallel Features | 7 (Group B) |
| Estimated Sprints | 5 |
| P1 (Critical) Features | 22 |
| P2 (Important) Features | 2 |
