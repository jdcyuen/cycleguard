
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