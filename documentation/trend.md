
# Trend Scoring Methodology

## 1. Purpose

The Trend score measures the direction and strength of the
market trend on a scale from 0 to 100.

The score combines three independent components:

- Moving Averages
- Price Structure
- ADX

The existing categorical Trend signal remains unchanged
while the numerical scoring methodology is developed
and validated.

## 2. Design Principles

1. Scoring rules must be configurable through YAML.
2. Scoring weights must not be hardcoded in Python.
3. Calculations must use the shared CalculationService.
4. Each rule must produce explainable evidence.
5. Each component must contribute independently.
6. Thresholds and weights must be historically validated.
7. Documentation must explain the rationale behind each rule.

## 3. Trend Scoring Architecture

The Trend score is calculated as a weighted combination of
three component scores.

| Component       | Weight | Status      |
|-----------------|-------:|-------------|
| Moving Averages | 40%    | Provisional |
| Price Structure | 35%    | Provisional |
| ADX             | 25%    | Provisional |
| **Total**       | **100%** |           |

Formula:

Trend Score =
    (Moving Average Score × 0.40)
  + (Price Structure Score × 0.35)
  + (ADX Score × 0.25)

The weights shown above are proposed initial values.
They are subject to historical validation.

## 4. Component Weight Rationale

### 4.1 Moving Averages — 40%

Moving averages provide the primary assessment of trend
direction, alignment, and persistence.

They receive the highest proposed weight because they
form the foundation of the Trend assessment.

### 4.2 Price Structure — 35%

Price structure evaluates the organization of swing highs
and swing lows, including continuation and potential
trend changes.

It receives a weight close to moving averages because
structural changes can reveal trend deterioration or
improvement.

### 4.3 ADX — 25%

ADX measures trend strength, while directional indicators
(+DI and -DI) help establish directional dominance.

It receives the lowest proposed weight because trend
strength alone does not establish bullish or bearish
direction.

## 5. Trend Score Interpretation

| Score  | Interpretation |
|--------|----------------|
| 0–20   | Very Bearish   |
| 21–40  | Bearish        |
| 41–59  | Neutral        |
| 60–79  | Bullish        |
| 80–100 | Very Bullish   |

These interpretation bands are provisional and require
historical validation.

## 6. Moving Average Component

The Moving Average component consists of four rules.

| Rule              | Weight | Status      |
|-------------------|-------:|-------------|
| Price vs SMA200   | 35%    | Provisional |
| SMA50 vs SMA200   | 30%    | Provisional |
| Price vs SMA50    | 20%    | Provisional |
| SMA50 Slope       | 15%    | Provisional |
| **Total**         | **100%** |           |

Formula:

Moving Average Score =
    (Price vs SMA200 Score × 0.35)
  + (SMA50 vs SMA200 Score × 0.30)
  + (Price vs SMA50 Score × 0.20)
  + (SMA50 Slope Score × 0.15)

Each rule produces a score between 0 and 100.

## 7. Implementation Status

| Item                              | Status      |
|-----------------------------------|-------------|
| Shared percentage difference      | Implemented |
| Price vs SMA200 calculation       | Implemented |
| Price vs SMA200 evidence          | Implemented |
| Price vs SMA200 scoring rules     | Pending     |
| Moving Average component score    | Pending     |
| Price Structure component score   | Pending     |
| ADX component score               | Pending     |
| Overall numerical Trend score     | Pending     |

No numerical scoring should be implemented until its
methodology has been documented and reviewed.
## 9. Historical Validation Methodology

### 9.1 Historical Data Requirements

- Primary market: S&P 500 (`^GSPC`).
- Use at least 20 years of daily historical data, preferably longer where reliable data is available.
- Calculate indicators using only information available on each historical evaluation date.
- Use closing prices as the evaluation reference.
- Prevent look-ahead bias by excluding future information from historical calculations.

The current two-year Trend calculation history is sufficient for live indicator calculations but not for validating the methodology across different market environments.

### 9.2 Forward-Looking Evaluation Periods

Evaluate each historical Trend score against subsequent market performance.

| Horizon | Trading Days | Purpose |
|---|---:|---|
| Short term | 21 | Near-term direction |
| Medium term | 63 | Intermediate trend |
| Long term | 126 | Sustained trend |

Measure forward returns, subsequent drawdowns, and volatility.

### 9.3 Market Environments

The historical dataset must include:

- Sustained bull markets.
- Sustained bear markets.
- Sideways and range-bound markets.
- High-volatility selloffs.
- Market recoveries and trend reversals.

A scoring methodology must not be approved solely because it performs well in one market environment.

### 9.4 Performance Measurements

Evaluate:

1. Relationship between Trend scores and subsequent returns.
2. Directional accuracy of bullish and bearish classifications.
3. Ability to identify deteriorating market conditions.
4. Ability to identify improving market conditions.
5. Frequency of unnecessary classification changes.
6. Behavior during significant market drawdowns.
7. Consistency across all three evaluation horizons.

### 9.5 Weight and Threshold Validation

Test the provisional component weights against reasonable alternatives.

| Component | Initial Weight |
|---|---:|
| Moving Averages | 40% |
| Price Structure | 35% |
| ADX | 25% |

Evaluate alternative weight combinations without assuming that the initial weights are optimal.

Apply the same process to Moving Average rule weights and Price vs SMA200 thresholds.

### 9.6 Out-of-Sample Testing

Divide historical observations chronologically into:

- Development period: methodology development.
- Validation period: parameter evaluation.
- Out-of-sample period: final independent evaluation.

Do not use the out-of-sample period to tune thresholds or weights.

Where practical, use walk-forward validation to evaluate whether results remain consistent as market conditions change.

### 9.7 Acceptance Criteria

A scoring rule or component must not be considered historically validated until:

- Its behavior is explainable.
- Its results are consistent across different market environments.
- Its performance is not dependent on a narrow set of dates.
- Its thresholds and weights demonstrate reasonable stability.
- Its out-of-sample performance supports its intended purpose.

### 9.8 Validation Objectives

Historical validation must distinguish between two objectives:

**Indicator Validation**

Determine whether each component measures what it is designed to measure.

**Predictive Validation**

Determine whether the combined Trend score provides useful information about subsequent market behavior.

This distinction helps prevent over-optimization and circular validation.

**Status: Approved methodology — implementation pending.**
