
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
| Price vs SMA200 scoring rules     | Implemented — provisional thresholds |
| Moving Average component score    | Pending     |
| Price Structure component score   | Pending     |
| ADX component score               | Pending     |
| Overall numerical Trend score     | Pending     |

The Price vs SMA200 scoring rule is implemented using
provisional thresholds and scores. These values must be
historically validated before being considered final.

## 8. Rule 1 — Price vs SMA200

### 8.1 Purpose

This rule measures the position of the current market price relative to its 200-day simple moving average.

The SMA200 provides a reference for the longer-term market trend.

- Price above SMA200 indicates bullish long-term price alignment.
- Price below SMA200 indicates bearish long-term price alignment.
- Price near SMA200 indicates neutral or potentially transitioning conditions.

This rule is the primary directional measurement within the Moving Average component.

### 8.2 Calculation

Price Spread Percentage =

    ((Current Price - SMA200) / SMA200) × 100

Example:

- Current Price: 5,150
- SMA200: 5,000
- Difference: +150
- Percentage Spread: +3.00%

The calculation uses the shared CalculationService percentage-difference method.

### 8.3 Rule Weight Rationale

Proposed Moving Average component weight: **35%**

This rule receives the highest proposed weight within the Moving Average component because it directly measures the current market price against its long-term trend reference.

It establishes the primary directional foundation for the Moving Average assessment.

Effective contribution to the overall Trend score:

40% × 35% = 14%

**Status: Provisional — subject to historical validation.**

### 8.4 Proposed Scoring Rules

| Price Spread Percentage | Score | Classification |
|---|---:|---|
| Below -5% | 0 | Strongly Bearish |
| -5% to below -1% | 25 | Bearish |
| -1% to +1% inclusive | 50 | Neutral |
| Above +1% to +5% | 75 | Bullish |
| Above +5% | 100 | Strongly Bullish |

Boundary handling:

- Exactly -5% receives 25.
- Exactly -1% receives 50.
- Exactly +1% receives 50.
- Exactly +5% receives 75.

**Status: Configured in YAML — thresholds remain provisional pending historical validation.**

### 8.5 Threshold Rationale

The proposed thresholds distinguish the degree of separation between current price and the long-term moving average.

- Below -5%: Significant bearish separation.
- Between -1% and -5%: Bearish price alignment.
- Within ±1%: Neutral zone intended to reduce sensitivity to small price differences.
- Between +1% and +5%: Bullish price alignment.
- Above +5%: Significant bullish separation.

These thresholds are initial design assumptions and are not yet historically validated.

### 8.6 Relationship to Other Moving Average Rules

Rule 1 measures current price relative to SMA200.

The other Moving Average rules evaluate different aspects of trend alignment:

| Rule | Primary Measurement |
|---|---|
| Price vs SMA200 | Current price relative to long-term trend |
| SMA50 vs SMA200 | Intermediate- and long-term moving-average alignment |
| Price vs SMA50 | Current price relative to intermediate trend |
| SMA50 Slope | Direction and progression of intermediate trend |

Historical validation must determine whether these rules provide complementary information or introduce excessive correlation.

### 8.7 Configuration Requirements

The following settings are maintained in `src/config/signals/trend.yaml`:

- Rule weight.
- Percentage spread thresholds.
- Score assigned to each classification.

Current configuration:

| Setting | Value |
|---|---:|
| Rule weight | 0.35 |
| Strongly bearish threshold | -5.0% |
| Bearish threshold | -1.0% |
| Bullish threshold | +1.0% |
| Strongly bullish threshold | +5.0% |

Configured scores:

| Classification | Score |
|---|---:|
| Strongly bearish | 0 |
| Bearish | 25 |
| Neutral | 50 |
| Bullish | 75 |
| Strongly bullish | 100 |

Python must not contain hardcoded scoring thresholds, scores, or rule weights.

### 8.8 Evidence Requirements

The rule must expose sufficient evidence to explain its calculation and result.

Existing evidence includes:

- Current market price.
- SMA200 value.
- Percentage difference between current price and SMA200.
- Calculated Rule 1 score.
- Comparison values and categorical status.
- Human-readable rule explanation.
- Human-readable explanation using the calculated market values.

The existing categorical Trend explanation must remain distinct from the numerical Rule 1 scoring result.

### 8.9 Required Unit Tests

Tests must verify:

- Price substantially below SMA200.
- Exactly -5%.
- Exactly -1%.
- Exactly 0%.
- Exactly +1%.
- Exactly +5%.
- Price substantially above SMA200.
- Missing or invalid percentage difference.
- Non-finite percentage values.
- Missing scoring configuration.
- Correct YAML threshold and score selection.
- Correct boundary classification.

### 8.10 Historical Validation Requirements

Evaluate:

1. Whether price relative to SMA200 identifies meaningful long-term trend direction.
2. Whether the proposed ±1% neutral zone reduces unnecessary classification changes.
3. Whether the ±5% thresholds distinguish meaningful market separation.
4. Whether the rule responds appropriately during market reversals.
5. Whether its contribution complements the other Moving Average rules.
6. Whether the proposed weight improves the overall Trend assessment out of sample.

### 8.11 Implementation Status

| Item | Status |
|---|---|
| SMA200 calculation | Implemented |
| Shared percentage difference | Implemented |
| Price vs SMA200 evidence | Implemented |
| YAML scoring thresholds | Configured |
| YAML scoring values | Configured |
| Rule scoring method | Implemented |
| Rule weight | Configured — provisional |
| Threshold validation | Pending |
| Historical validation | Pending |

The scoring implementation exists, but the thresholds and weights remain provisional until historical validation supports their continued use.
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

## 10. Rule 2 — SMA50 vs SMA200

### 10.1 Purpose

This rule measures the relationship between the 50-day and 200-day simple moving averages.

- SMA50 above SMA200 indicates bullish intermediate- and long-term alignment.
- SMA50 below SMA200 indicates bearish intermediate- and long-term alignment.
- SMA50 near SMA200 indicates neutral or transitioning alignment.

This rule evaluates underlying trend structure independently of short-term price fluctuations.

### 10.2 Calculation

SMA Spread Percentage =
    ((SMA50 - SMA200) / SMA200) × 100

Example:

- SMA50: 5,150
- SMA200: 5,000
- Difference: +150
- Percentage Spread: +3.00%

The calculation should use the shared CalculationService percentage-difference method.

### 10.3 Rule Weight Rationale

Proposed Moving Average component weight: **30%**

This rule receives the second-highest proposed weight within the Moving Average component.

It measures sustained trend alignment, but should not dominate the direct long-term price measurement provided by Rule 1.

Effective contribution to the overall Trend score:

40% × 30% = 12%

**Status: Provisional — subject to historical validation.**

### 10.4 Proposed Scoring Rules

| SMA Spread Percentage | Score | Classification |
|-----------------------|------:|----------------|
| Below -5% | 0 | Strongly Bearish |
| -5% to below -1% | 25 | Bearish |
| -1% to +1% inclusive | 50 | Neutral |
| Above +1% to +5% | 75 | Bullish |
| Above +5% | 100 | Strongly Bullish |

Boundary handling:

- Exactly -5% receives 25.
- Exactly -1% receives 50.
- Exactly +1% receives 50.
- Exactly +5% receives 75.

**Status: Proposed — not yet implemented.**

### 10.5 Threshold Rationale

The proposed thresholds distinguish meaningful separation between the intermediate- and long-term moving averages.

- Beyond ±5%: Significant moving-average separation.
- Between ±1% and ±5%: Directional alignment.
- Within ±1%: Neutral zone intended to reduce sensitivity to small differences.

These thresholds are initial design assumptions, not historically validated market boundaries.

### 10.6 Relationship to Rule 1

| Characteristic | Rule 1: Price vs SMA200 | Rule 2: SMA50 vs SMA200 |
|---|---|---|
| Comparison | Current price vs SMA200 | SMA50 vs SMA200 |
| Measures | Current price alignment | Moving-average alignment |
| Sensitivity | More responsive | More persistent |
| Primary purpose | Long-term price position | Underlying trend structure |

Although the rules measure different relationships, their signals may be correlated.

Historical validation must determine whether including both rules improves the overall Trend assessment rather than double-counting similar market conditions.

### 10.7 Configuration Requirements

Once approved for implementation, the following must be configurable in `src/config/signals/trend.yaml`:

- Rule weight.
- Percentage spread thresholds.
- Score assigned to each classification.
- Classification labels, if supported by the scoring architecture.

Python must not contain hardcoded scoring thresholds, scores, or rule weights.

### 10.8 Required Unit Tests

Before considering the rule complete, test:

- SMA50 substantially below SMA200.
- Exactly -5%.
- Exactly -1%.
- Exactly 0%.
- Exactly +1%.
- Exactly +5%.
- SMA50 substantially above SMA200.
- Missing SMA50.
- Missing SMA200.
- Zero or invalid SMA200.
- Non-finite values.
- Missing scoring configuration.

### 10.9 Historical Validation Requirements

Evaluate:

1. Whether SMA50/SMA200 alignment identifies sustained trends.
2. Whether the rule reacts too slowly during trend reversals.
3. Whether it provides information beyond Rule 1.
4. Whether the proposed ±1% neutral band reduces noise.
5. Whether the ±5% thresholds distinguish meaningful trend separation.
6. Whether the rule improves out-of-sample Trend score performance.

### 10.10 Implementation Status

| Item | Status |
|---|---|
| SMA50 calculation | Existing indicator |
| SMA200 calculation | Existing indicator |
| Percentage spread calculation | Pending |
| Trend evidence | Pending |
| Rule weight | Provisional |
| Thresholds | Awaiting historical validation |
| Numerical scoring | Not implemented |
| Historical validation | Pending |

No numerical scoring should be implemented until its methodology has been documented and reviewed.

## 11. Rule 3 — Price vs SMA50

### 11.1 Purpose

This rule measures the position of the current market price relative to its 50-day simple moving average.

The SMA50 provides a reference for the intermediate-term market trend.

- Price above SMA50 indicates bullish intermediate-term price alignment.
- Price below SMA50 indicates bearish intermediate-term price alignment.
- Price near SMA50 indicates neutral or potentially transitioning conditions.

This rule measures intermediate-term price alignment independently of the longer-term SMA200 measurement.

### 11.2 Calculation

Price Spread Percentage =

    ((Current Price - SMA50) / SMA50) × 100

Example:

- Current Price: 5,150
- SMA50: 5,000
- Difference: +150
- Percentage Spread: +3.00%

The calculation must use the shared CalculationService percentage-difference method.

### 11.3 Rule Weight Rationale

Proposed Moving Average component weight: **20%**

This rule receives the third-highest proposed weight within the Moving Average component.

It measures intermediate-term price alignment and provides a more responsive assessment of recent market direction than the SMA200 comparison.

Its weight is lower than Rules 1 and 2 because short-term price fluctuations can produce temporary changes in the relationship between price and SMA50.

Effective contribution to the overall Trend score:

40% × 20% = 8%

**Status: Provisional — subject to historical validation.**

### 11.4 Proposed Scoring Rules

| Price Spread Percentage | Score | Classification |
|---|---:|---|
| Below -5% | 0 | Strongly Bearish |
| -5% to below -1% | 25 | Bearish |
| -1% to +1% inclusive | 50 | Neutral |
| Above +1% to +5% | 75 | Bullish |
| Above +5% | 100 | Strongly Bullish |

Boundary handling:

- Exactly -5% receives 25.
- Exactly -1% receives 50.
- Exactly 0% receives 50.
- Exactly +1% receives 50.
- Exactly +5% receives 75.

**Status: Proposed — not yet implemented.**

### 11.5 Threshold Rationale

The proposed thresholds provide a consistent scoring scale across the three price and moving-average comparison rules.

- Below -5%: Significant bearish price separation.
- Between -1% and -5%: Bearish intermediate-term price alignment.
- Within ±1%: Neutral zone intended to reduce sensitivity to small price differences.
- Between +1% and +5%: Bullish intermediate-term price alignment.
- Above +5%: Significant bullish price separation.

Using the same initial thresholds makes the three rules easier to compare.

However, historical validation must determine whether the shorter-term SMA50 comparison requires different thresholds because of its greater sensitivity to recent price movements.

These thresholds are initial design assumptions and are not historically validated.

### 11.6 Relationship to Rules 1 and 2

| Rule | Primary Measurement |
|---|---|
| Rule 1: Price vs SMA200 | Current price relative to long-term trend |
| Rule 2: SMA50 vs SMA200 | Intermediate- and long-term moving-average alignment |
| Rule 3: Price vs SMA50 | Current price relative to intermediate-term trend |

Rule 3 provides a more responsive measurement of price alignment than Rule 1.

It may identify improving or deteriorating intermediate-term conditions before the longer-term SMA200 relationship changes.

However, the three rules may produce correlated signals.

Historical validation must determine whether Rule 3 provides useful additional information or introduces excessive sensitivity and double-counting.

### 11.7 Configuration Requirements

Once approved for implementation, the following settings must be configurable in `src/config/signals/trend.yaml`:

- Rule weight.
- Percentage spread thresholds.
- Score assigned to each classification.
- Classification labels, if supported by the scoring architecture.

Python must not contain hardcoded scoring thresholds, scores, or rule weights.

### 11.8 Evidence Requirements

The rule must expose sufficient evidence to explain its calculation and result.

Required evidence includes:

- Current market price.
- SMA50 value.
- Percentage difference between current price and SMA50.
- Calculated Rule 3 score.
- Applied scoring classification.
- Configured rule weight.
- Human-readable explanation of the calculation and result.

The numerical Rule 3 explanation must remain distinct from the existing categorical Trend explanation.

### 11.9 Required Unit Tests

Tests must verify:

- Price substantially below SMA50.
- Exactly -5%.
- Exactly -1%.
- Exactly 0%.
- Exactly +1%.
- Exactly +5%.
- Price substantially above SMA50.
- Missing SMA50.
- Invalid or zero SMA50.
- Missing or invalid percentage difference.
- Non-finite percentage values.
- Missing scoring configuration.
- Correct YAML threshold and score selection.
- Correct boundary classification.

### 11.10 Historical Validation Requirements

Evaluate:

1. Whether price relative to SMA50 identifies meaningful intermediate-term trend direction.
2. Whether the proposed ±1% neutral zone reduces unnecessary classification changes.
3. Whether the ±5% thresholds distinguish meaningful price separation.
4. Whether the rule responds appropriately during market reversals.
5. Whether the rule identifies changes earlier than Rule 1.
6. Whether its signals complement Rules 1 and 2.
7. Whether the proposed 20% weight improves the overall Trend assessment out of sample.

### 11.11 Implementation Status

| Item | Status |
|---|---|
| SMA50 calculation | Existing indicator |
| Shared percentage difference | Existing calculation service |
| Price vs SMA50 evidence | Pending |
| YAML scoring thresholds | Pending |
| YAML scoring values | Pending |
| Rule scoring method | Not implemented |
| Rule weight | Proposed — 20% |
| Threshold validation | Pending |
| Historical validation | Pending |

No numerical scoring should be implemented until its methodology has been documented and reviewed.


## 12. Rule 4 — SMA50 Slope

### 12.1 Purpose

This rule measures the direction and magnitude of change in the 50-day simple moving average over a defined historical period.

The SMA50 slope provides evidence about the progression of the intermediate-term market trend.

- Rising SMA50 indicates improving intermediate-term trend direction.
- Falling SMA50 indicates deteriorating intermediate-term trend direction.
- Relatively unchanged SMA50 indicates a flat or neutral intermediate-term trend.

Unlike Rules 1 and 3, which measure current price relative to a moving average, this rule measures the direction of the moving average itself.

### 12.2 Calculation

Proposed measurement period: **20 trading days**.

SMA50 Slope Percentage =

    ((Current SMA50 - SMA50 from 20 Trading Days Ago)
    / SMA50 from 20 Trading Days Ago) × 100

Example:

- Current SMA50: 5,100
- SMA50 20 trading days ago: 5,050
- Difference: +50
- Percentage Slope: +0.99%

The calculation measures the percentage change in SMA50 over the 20-trading-day measurement period.

The implementation must use the shared CalculationService percentage-difference method.

The historical SMA50 value must be calculated using information available on the evaluation date, without look-ahead bias.

### 12.3 Rule Weight Rationale

Proposed Moving Average component weight: **15%**

This rule receives the lowest proposed weight within the Moving Average component.

It measures the progression of the intermediate-term trend rather than the current position of price or the alignment of moving averages.

Its lower weight reflects the possibility that slope measurements may lag turning points or remain temporarily positive or negative during market transitions.

Effective contribution to the overall Trend score:

40% × 15% = 6%

**Status: Provisional — subject to historical validation.**

### 12.4 Proposed Scoring Rules

| SMA50 Slope Percentage | Score | Classification |
|---|---:|---|
| Below -1.0% | 0 | Strongly Bearish |
| -1.0% to below -0.2% | 25 | Bearish |
| -0.2% to +0.2% inclusive | 50 | Neutral |
| Above +0.2% to +1.0% | 75 | Bullish |
| Above +1.0% | 100 | Strongly Bullish |

Boundary handling:

- Exactly -1.0% receives 25.
- Exactly -0.2% receives 50.
- Exactly 0% receives 50.
- Exactly +0.2% receives 50.
- Exactly +1.0% receives 75.

**Status: Proposed — not yet implemented.**

### 12.5 Threshold Rationale

The proposed thresholds distinguish the magnitude of intermediate-term moving-average progression.

- Below -1.0%: Significant deterioration in the SMA50.
- Between -0.2% and -1.0%: Bearish intermediate-term progression.
- Within ±0.2%: Neutral zone representing relatively flat SMA50 progression.
- Between +0.2% and +1.0%: Bullish intermediate-term progression.
- Above +1.0%: Significant improvement in the SMA50.

The neutral zone is intended to reduce sensitivity to small changes that may not represent meaningful trend progression.

The thresholds are initial design assumptions and must be historically validated.

### 12.6 Measurement Period Rationale

The proposed 20-trading-day lookback represents approximately one trading month.

It is intended to:

- Reduce sensitivity to daily SMA50 fluctuations.
- Measure sustained intermediate-term progression.
- Provide a consistent comparison period.
- Complement the current-price comparisons in Rules 1 and 3.

Historical validation must determine whether 20 trading days is an appropriate measurement period.

Alternative periods should be evaluated to determine whether shorter or longer lookbacks provide more reliable results.

### 12.7 Relationship to Other Moving Average Rules

| Rule | Primary Measurement |
|---|---|
| Rule 1: Price vs SMA200 | Current price relative to long-term trend |
| Rule 2: SMA50 vs SMA200 | Intermediate- and long-term moving-average alignment |
| Rule 3: Price vs SMA50 | Current price relative to intermediate-term trend |
| Rule 4: SMA50 Slope | Direction and progression of intermediate-term trend |

Rule 4 adds information about whether the intermediate-term moving average is rising, falling, or relatively flat.

It complements the other rules by measuring trend progression rather than price position or moving-average alignment.

Historical validation must determine whether this additional measurement improves the Moving Average component or introduces redundant information.

### 12.8 Configuration Requirements

The following settings must be configurable in `src/config/signals/trend.yaml`:

- Rule weight.
- SMA50 slope measurement period.
- Percentage slope thresholds.
- Score assigned to each classification.
- Classification labels, if supported by the scoring architecture.

Proposed configuration values:

| Setting | Proposed Value |
|---|---:|
| Rule weight | 0.15 |
| Lookback period | 20 trading days |
| Strongly bearish threshold | -1.0% |
| Bearish threshold | -0.2% |
| Bullish threshold | +0.2% |
| Strongly bullish threshold | +1.0% |

Proposed scores:

| Classification | Score |
|---|---:|
| Strongly bearish | 0 |
| Bearish | 25 |
| Neutral | 50 |
| Bullish | 75 |
| Strongly bullish | 100 |

Python must not contain hardcoded scoring thresholds, scores, lookback periods, or rule weights.

### 12.9 Evidence Requirements

The rule must expose sufficient evidence to explain its calculation and result.

Required evidence includes:

- Current SMA50 value.
- Historical SMA50 value from 20 trading days earlier.
- Measurement period.
- SMA50 percentage slope.
- Calculated Rule 4 score.
- Applied scoring classification.
- Configured rule weight.
- Human-readable explanation of the calculation and result.

The evidence must make it possible to distinguish the current SMA50 value from its historical comparison value.

### 12.10 Required Unit Tests

Tests must verify:

- Strongly negative SMA50 slope.
- Exactly -1.0%.
- Exactly -0.2%.
- Exactly 0%.
- Exactly +0.2%.
- Exactly +1.0%.
- Strongly positive SMA50 slope.
- Rising SMA50.
- Falling SMA50.
- Flat SMA50.
- Missing current SMA50.
- Missing historical SMA50.
- Zero or invalid historical SMA50.
- Insufficient historical data.
- Non-finite percentage values.
- Missing scoring configuration.
- Correct YAML threshold and score selection.
- Correct boundary classification.
- Correct historical lookback selection.

### 12.11 Historical Validation Requirements

Evaluate:

1. Whether SMA50 slope identifies meaningful intermediate-term trend progression.
2. Whether the 20-trading-day measurement period provides an appropriate balance between responsiveness and stability.
3. Whether the proposed ±0.2% neutral zone reduces unnecessary classification changes.
4. Whether the ±1.0% thresholds distinguish meaningful trend deterioration and improvement.
5. Whether the rule responds appropriately during market reversals.
6. Whether the rule provides information beyond Rules 1, 2, and 3.
7. Whether alternative lookback periods improve reliability.
8. Whether the proposed 15% weight improves the Moving Average component out of sample.

### 12.12 Implementation Status

| Item | Status |
|---|---|
| Current SMA50 calculation | Existing indicator |
| Historical SMA50 retrieval | Pending |
| Shared percentage difference | Existing calculation service |
| SMA50 slope calculation | Not implemented |
| SMA50 slope evidence | Pending |
| YAML measurement period | Pending |
| YAML scoring thresholds | Pending |
| YAML scoring values | Pending |
| Rule scoring method | Not implemented |
| Rule weight | Proposed — 15% |
| Threshold validation | Pending |
| Historical validation | Pending |

No numerical scoring should be implemented until its methodology has been documented and reviewed.