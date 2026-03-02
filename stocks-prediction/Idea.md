# 🏦 NSE BANKING MOMENTUM ORCHESTRATOR

## Daily Dual-Phase System Specification (LLM Context Version)

---

# 🌆 EVENING PIPELINE (Structural Engine – 6 PM IST)

---

# 🔵 PHASE E1 — Data Snapshot & Validation

## 🎯 Objective

Create a clean, frozen, validated end-of-day dataset for NSE Banking universe.

---

## 📥 Required Inputs

- NSE Banking constituents list
- Daily OHLCV (adjusted preferred)
- NIFTY Bank index OHLCV
- Corporate actions (splits/dividends)
- Minimum liquidity threshold config

---

## 🛠 Required Tools (MANDATORY)

- `market_data_loader`
- `corporate_action_adjuster`
- `data_validator`
- `liquidity_filter`

LLM MUST NOT:

- Compute adjustments
- Infer missing data
- Estimate liquidity

All numerical work done by tools.

---

## 🔄 Process

1. Fetch raw daily data.
2. Apply corporate action adjustments.
3. Remove stocks:
   - Missing data
   - Illiquid (below threshold)

4. Validate:
   - No NaN in OHLCV
   - Price > 0
   - Volume > 0

5. Freeze dataset (immutable snapshot ID).

---

## 📤 Output Schema

```json
{
  "snapshot_id": "uuid",
  "snapshot_date": "YYYY-MM-DD",
  "validated_universe": [...],
  "index_data": {...},
  "data_integrity_status": "PASS | FAIL"
}
```

---

## ❌ Failure Conditions

- Missing index data
- > 10% universe invalid
- Corporate action mismatch

If fail → Abort pipeline.

---

## 🤖 Specialized Model Needed?

No.

Pure deterministic processing.

---

# 🔵 PHASE E2 — Domestic Regime Classification

## 🎯 Objective

Determine if banking momentum strategy is allowed today.

---

## 📥 Inputs

- NIFTY Bank OHLCV history (minimum 200 days)

---

## 🛠 Tools

- `indicator_calculator`
- `regime_classifier`

LLM MUST NOT:

- Calculate moving averages
- Infer regime heuristically

---

## 🔄 Process (Tool-Driven)

Tool computes:

- 50DMA
- 200DMA
- 30-day return
- ATR volatility
- Slope of 50DMA

Regime rules (configurable):

- Bullish:
  - Price > 50DMA
  - 50DMA slope > 0
  - 30D return > 0

- Neutral:
  - Mixed signals

- Bearish:
  - Price < 50DMA
  - 50DMA slope negative

---

## 📤 Output

```json
{
  "regime": "Bullish | Neutral | Bearish",
  "momentum_allowed": true,
  "regime_confidence": 0.0-1.0
}
```

---

## ❌ Failure

If insufficient history → Abort.

---

## 🤖 Specialized Model?

No. Deterministic technical classification.

---

# 🔵 PHASE E3 — Relative Strength Ranking

## 🎯 Objective

Rank banking stocks relative to sector index.

---

## 📥 Inputs

- Stock 3M return
- Bank index 3M return

---

## 🛠 Tools

- `return_calculator`
- `relative_strength_ranker`

LLM MUST NOT compute returns.

---

## 🔄 Process

Tool computes:

```
RS = Stock_3M_Return − BankIndex_3M_Return
```

Rank percentile within sector.

Select top 30%.

---

## 📤 Output

```json
{
  "rs_ranked_stocks": [
    {
      "stock": "ICICIBANK",
      "rs_value": 0.14,
      "percentile": 88
    }
  ]
}
```

---

## 🤖 Specialized Model?

No.

---

# 🔵 PHASE E4 — Momentum Confirmation

## 🎯 Objective

Ensure trend structure supports continuation.

---

## 📥 Inputs

- 20DMA
- 50DMA
- RSI(14)
- Volume MA

---

## 🛠 Tools

- `indicator_calculator`
- `trend_validator`

---

## 🔄 Process

For each RS-qualified stock:

Tool checks:

- Price > 50DMA
- 20DMA > 50DMA
- RSI between 55–70
- Volume MA stable or increasing

Reject if any fail.

---

## 📤 Output

```json
{
  "momentum_validated": [
    {
      "stock": "ICICIBANK",
      "trend_score": 0.78
    }
  ]
}
```

---

## 🤖 Specialized Model?

No.

---

# 🔵 PHASE E5 — Technical Composite Scoring

## 🎯 Objective

Generate deterministic technical score.

---

## 📥 Inputs

- RS percentile
- 1M return
- Trend slope
- Volatility stability (inverse ATR normalized)

---

## 🛠 Tools

- `factor_normalizer`
- `weighted_score_calculator`

---

## 🔄 Process

All factors normalized 0–1.

Formula (config-driven):

```
TechnicalScore =
  w1*RS +
  w2*Return1M +
  w3*TrendSlope +
  w4*VolatilityStability
```

LLM MUST NOT compute.

---

## 📤 Output

```json
{
  "technical_candidates": [
    {
      "stock": "ICICIBANK",
      "technical_score": 0.83
    }
  ]
}
```

---

## 🤖 Specialized Model?

No.

---

# 🌅 MORNING PIPELINE (Global Overlay – 8:30 AM IST)

---

# 🟢 PHASE M1 — Global Market Data Collection

## 🎯 Objective

Fetch overnight global macro signals.

---

## 📥 Inputs

- GIFT Nifty %
- S&P 500 %
- US Bank Index %
- US 10Y yield delta
- DXY change

---

## 🛠 Tools

- `global_market_fetcher`
- `bond_yield_fetcher`
- `currency_index_fetcher`

---

## 📤 Output

```json
{
  "gift_nifty_pct": -0.6,
  "sp500_pct": -0.8,
  "us_bank_pct": -1.4,
  "us10y_delta": 0.07,
  "dxy_delta": 0.3
}
```

---

## 🤖 Specialized Model?

No.

Pure numeric fetch.

---

# 🟢 PHASE M2 — News & Sentiment Processing

## 🎯 Objective

Assess sector and stock-specific sentiment.

---

## 📥 Inputs

- Banking news articles (past 12–18 hrs)
- RBI announcements
- Earnings releases
- Major macro headlines

---

## 🛠 Tools

- `news_scraper`
- `financial_sentiment_model`
- `entity_extractor`

---

## 🔄 Process

1. Extract banking-related articles.
2. Identify entity (bank name).
3. Apply sentiment scoring model.
4. Aggregate sentiment per stock and sector.

---

## 📤 Output

```json
{
  "sector_sentiment_score": -0.12,
  "stock_sentiment": {
    "ICICIBANK": 0.18
  }
}
```

---

## 🤖 Specialized Model Required?

YES.

Recommended:

- Financial-domain NLP model
- FinBERT-style transformer
- Named entity recognition

LLM should NOT perform raw sentiment scoring.

---

# 🟢 PHASE M3 — Global Risk Score Calculation

## 🎯 Objective

Convert macro signals into unified risk score.

---

## 🛠 Tools

- `normalizer`
- `risk_score_calculator`

---

## 🔄 Process

Normalize each input to -1 to +1 scale.

Compute weighted sum:

```
GlobalRiskScore =
  w1*Gift +
  w2*SP500 +
  w3*US_Banks +
  w4*YieldDelta +
  w5*DXY
```

---

## 📤 Output

```json
{
  "global_risk_score": -0.38,
  "risk_bias": "Mild Risk-Off"
}
```

---

## 🤖 Specialized Model?

No.

---

# 🟢 PHASE M4 — Score Adjustment

## 🎯 Objective

Adjust structural score based on risk overlay.

---

## 🛠 Tools

- `score_adjuster`

---

## 🔄 Process

```
AdjustedScore =
  TechnicalScore
  × (1 + GlobalRiskScore × Sensitivity)
  × (1 + StockSentiment)
```

All computed via tool.

---

## 📤 Output

```json
{
  "adjusted_candidates": [
    {
      "stock": "ICICIBANK",
      "adjusted_score": 0.71
    }
  ]
}
```

---

# 🟢 PHASE M5 — Portfolio Risk Filtering

## 🎯 Objective

Ensure shortlist stability.

---

## 🛠 Tools

- `correlation_matrix_generator`
- `ranking_engine`
- `liquidity_validator`

---

## 🔄 Process

1. Remove highly correlated pairs.
2. Enforce max N stocks (e.g., 3–5).
3. Apply minimum adjusted score threshold.
4. Rank descending.

---

## 📤 Final Output

```json
{
  "final_shortlist": [
    {
      "stock": "ICICIBANK",
      "final_score": 0.71
    }
  ],
  "regime": "Bullish",
  "risk_bias": "Mild Risk-Off",
  "strategy_version": "bank_momentum_v1"
}
```

---

# 🧠 Model Requirements Summary

| Phase | Needs Specialized Model? | Type                      |
| ----- | ------------------------ | ------------------------- |
| E1–E5 | No                       | Deterministic quant tools |
| M1    | No                       | Market data fetch         |
| M2    | Yes                      | Financial NLP model       |
| M3    | No                       | Weighted numeric model    |
| M4    | No                       | Deterministic math        |
| M5    | No                       | Correlation + ranking     |

---

# ⚠️ Important Architectural Rule

LLM:

- Orchestrates
- Validates outputs
- Decides phase transitions
- Logs reasoning

LLM MUST NEVER:

- Compute indicators
- Compute scores
- Estimate probabilities
- Perform sentiment classification

All numeric work = tools.

---
