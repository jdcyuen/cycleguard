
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

## 13. Rule 1 — Market Structure

### 13.1 Purpose

Market Structure evaluates the sequence and relationship of confirmed price swing highs and swing lows to identify the prevailing directional structure of the market.

It establishes whether the market is exhibiting:

- Bullish structure
- Bearish structure
- Ranging or mixed structure

Market Structure is the foundational element of the Price Structure component.

It describes the prevailing condition rather than an individual breakout or reversal event. Break of Structure (BoS) and Change of Character (CHoCH) are evaluated separately.

### 13.2 Structural Definitions

Market Structure uses confirmed swing highs and swing lows.

A bullish structure is characterized by:

- Higher Highs (HH)
- Higher Lows (HL)

A bearish structure is characterized by:

- Lower Highs (LH)
- Lower Lows (LL)

A ranging or mixed structure exists when:

- Swing highs and lows do not establish a consistent directional sequence.
- Bullish and bearish structural characteristics conflict.
- There are insufficient confirmed swing points to establish a reliable directional structure.

The classification must use confirmed pivots only. Unconfirmed pivots must not influence the Market Structure score.

### 13.3 Classification Requirements

The classification process must:

1. Retrieve confirmed swing highs and swing lows.
2. Evaluate their chronological sequence.
3. Compare successive swing highs.
4. Compare successive swing lows.
5. Determine whether the combined sequence establishes bullish, bearish, or ranging/mixed structure.
6. Record the evidence supporting the classification.

A bullish classification requires a consistent higher-high and higher-low sequence.

A bearish classification requires a consistent lower-high and lower-low sequence.

Conflicting or insufficient evidence must produce a ranging/mixed classification.

The classification must not infer a directional trend from a single swing point.

### 13.4 Proposed Scoring Rules

The proposed Market Structure scoring scale is:

| Classification | Score |
|---|---:|
| Bullish | 100 |
| Ranging / Mixed | 50 |
| Bearish | 0 |

These scores represent directional structural conditions.

The neutral score of 50 ensures that a ranging or mixed structure does not independently create a bullish or bearish directional bias.

The proposed scoring values are provisional and subject to historical validation.

### 13.5 Price Structure Component Weight

The Price Structure component contributes 35% to the overall Trend score.

The proposed internal allocation is:

| Element | Weight within Price Structure |
|---|---:|
| Market Structure | 50% |
| Break of Structure (BoS) | 30% |
| Change of Character (CHoCH) | 20% |
| Total | 100% |

The resulting effective contributions to the overall Trend score are:

| Element | Effective Trend contribution |
|---|---:|
| Market Structure | 17.50% |
| Break of Structure (BoS) | 10.50% |
| Change of Character (CHoCH) | 7.00% |
| Total Price Structure contribution | 35.00% |

#### Rationale for the Allocation

The allocation reflects the different roles and evidentiary strength of the three structural elements.

**Market Structure — 50%**

Market Structure receives the largest allocation because it establishes the prevailing directional condition using confirmed swing highs and swing lows.

It provides the foundation for interpreting subsequent structural events. Neither BoS nor CHoCH should independently override the broader structural classification.

**Break of Structure (BoS) — 30%**

BoS receives the second-largest allocation because it provides evidence of continuation in the direction of the prevailing structure.

A confirmed structural break demonstrates that price has moved beyond an established structural boundary in the direction of the existing trend.

This provides stronger continuation evidence than simply observing that the existing structure remains intact.

**Change of Character (CHoCH) — 20%**

CHoCH receives a lower allocation because it identifies a potential change in directional behavior rather than confirming a completed reversal.

A CHoCH can provide an early warning that the prevailing trend is weakening. However, price can subsequently resume its original direction without establishing a sustained reversal.

Giving CHoCH a larger weight than BoS could make the Trend score excessively sensitive to early reversal warnings and temporary countertrend movements.

#### Why BoS Receives More Weight Than CHoCH

The proposed 30% BoS and 20% CHoCH allocation expresses a deliberate distinction:

- Confirmed continuation evidence receives greater weight than a potential reversal warning.
- An established structural condition remains the primary reference for directional assessment.
- An early warning should influence the score without automatically overturning the prevailing trend.

The alternative allocations must also be considered during historical validation:

| Allocation scenario | Market Structure | BoS | CHoCH |
|---|---:|---:|---:|
| Proposed | 50% | 30% | 20% |
| Reversed BoS/CHoCH | 50% | 20% | 30% |
| Equal BoS/CHoCH | 50% | 25% | 25% |

The proposed allocation is a design hypothesis, not an empirically established optimum.

Historical validation must compare these alternatives across bullish markets, bearish markets, corrections, ranging conditions, and market transitions.

The evaluation should determine whether the proposed allocation improves trend classification, reduces false signals, and identifies meaningful directional changes without excessive sensitivity to temporary price movements.

All weights remain provisional until historical validation is completed.

### 13.6 Relationship to BoS and CHoCH

Market Structure, BoS, and CHoCH must remain separate scoring elements.

Market Structure describes the current sequence of confirmed swing highs and lows.

BoS identifies a confirmed structural break in the direction of the prevailing trend.

CHoCH identifies a potential change in the prevailing directional structure.

A CHoCH event must not automatically change the Market Structure classification.

A reversal requires subsequent confirmed structural evidence.

This separation prevents an individual price event from overriding the broader structural condition.

### 13.7 Configuration Requirements

All Market Structure parameters must be configurable through the Trend YAML configuration.

Configuration must include:

- Pivot confirmation period.
- Swing lookback period.
- Minimum required swing points.
- Structural consistency threshold.
- Bullish score.
- Ranging/mixed score.
- Bearish score.
- Market Structure component weight.

No scoring thresholds or weights should be hardcoded in the signal implementation.

The existing Trend configuration values must remain the initial defaults unless historical validation justifies a change.

### 13.8 Evidence Requirements

The Market Structure result must expose:

- Market Structure classification.
- Confirmed swing highs used.
- Confirmed swing lows used.
- Chronological swing sequence.
- Higher-high and higher-low determinations.
- Lower-high and lower-low determinations.
- Number of confirmed swing points.
- Structural consistency assessment.
- Assigned score.
- Configured component weight.
- Explanation supporting the classification.

The evidence must allow the user to understand why the signal classified the market as bullish, bearish, or ranging/mixed.

### 13.9 Required Unit Tests

Tests must cover:

- Consistent higher-high and higher-low sequences.
- Consistent lower-high and lower-low sequences.
- Mixed swing sequences.
- Ranging structures.
- Insufficient confirmed swing points.
- Unconfirmed pivots.
- Chronological ordering of swing points.
- Structural consistency threshold boundaries.
- Missing swing data.
- Invalid swing data.
- Missing configuration.
- Invalid scoring configuration.
- Correct score assignment.
- Correct component weight application.
- Deterministic results for identical inputs.

### 13.10 Historical Validation Requirements

Historical validation must evaluate:

- Classification accuracy across bullish, bearish, and ranging markets.
- Sensitivity to pivot confirmation periods.
- Sensitivity to swing lookback periods.
- Sensitivity to minimum swing-point requirements.
- Stability of structural classifications.
- Frequency of false bullish and bearish classifications.
- Performance during market transitions.
- Incremental value compared with moving-average signals.
- Interaction with BoS and CHoCH.
- Out-of-sample performance.

Validation must include multiple market environments and avoid optimizing parameters exclusively for one historical period.

### 13.11 Implementation Status

Market Structure scoring methodology is documented.

The existing price-structure analysis provides the foundation for confirmed swing-point identification and structural classification.

The following remain subject to implementation verification:

- Configurable Market Structure scoring.
- Explicit score assignment.
- Configurable component weighting.
- Complete evidence exposure.
- Integration into the overall Trend score.

Historical validation remains pending.

The proposed scoring values and weights must not be considered final until validation is complete.

## 14. Rule 2 — Market Structure: Break of Structure (BoS)

### 14.1 Purpose

Break of Structure (BoS) identifies a confirmed price movement beyond an established structural boundary in the direction of the prevailing market structure.

BoS is used to determine whether the existing directional trend is demonstrating continuation.

Market Structure describes the prevailing sequence of confirmed swing highs and swing lows.

BoS adds evidence that price is continuing in the direction established by that structure.

The purpose of BoS scoring is to strengthen confidence in an established trend when continuation is confirmed.

BoS is not intended to independently establish the prevailing market direction.

### 14.2 What Constitutes a Break of Structure

A valid BoS requires a confirmed structural level and a confirmed price break in the direction of the prevailing structure.

**Bullish BoS**

A bullish BoS occurs when:

- The prevailing Market Structure is bullish.
- A previously confirmed swing high establishes the structural resistance level.
- A subsequent completed price bar closes above that swing high.

This confirms an upward structural continuation event.

**Bearish BoS**

A bearish BoS occurs when:

- The prevailing Market Structure is bearish.
- A previously confirmed swing low establishes the structural support level.
- A subsequent completed price bar closes below that swing low.

This confirms a downward structural continuation event.

A wick or temporary intraday penetration beyond a structural level does not constitute a confirmed BoS.

Only completed closing prices may confirm a structural break.

### 14.3 Why BoS Is Used in Trend Assessment

Market Structure identifies the prevailing directional condition, but that condition alone does not establish whether the trend is continuing to make progress.

BoS provides additional evidence by identifying confirmed continuation beyond an established structural boundary.

The distinction is important:

- Market Structure establishes the prevailing direction.
- BoS confirms continuation in that direction.
- CHoCH warns that the prevailing direction may be changing.

This separation allows CycleGuard to distinguish an established trend from one demonstrating continued directional movement.

BoS therefore contributes additional confirmation without replacing the underlying Market Structure classification.

### 14.4 Relationship Between BoS and CHoCH

The direction of a structural break must be interpreted in relation to the prevailing Market Structure.

In bullish structure:

- A confirmed break above a previous swing high is bullish BoS.
- A confirmed break below a previous higher low is a potential bearish CHoCH.

In bearish structure:

- A confirmed break below a previous swing low is bearish BoS.
- A confirmed break above a previous lower high is a potential bullish CHoCH.

A break against the prevailing structure must not be incorrectly classified as BoS.

A CHoCH event does not automatically establish a completed reversal.

### 14.5 Proposed Scoring Rules

BoS uses the common 0–100 Trend scoring scale.

The proposed scoring rules are:

| BoS condition | Score | Interpretation |
|---|---:|---|
| Confirmed bullish BoS | 100 | Strong bullish continuation evidence |
| No confirmed BoS | 50 | No additional directional continuation evidence |
| Confirmed bearish BoS | 0 | Strong bearish continuation evidence |

The scores are directional:

- 100 represents confirmed bullish continuation.
- 50 represents the absence of confirmed continuation evidence.
- 0 represents confirmed bearish continuation.

The neutral score does not indicate that the market is ranging or that the prevailing structure has weakened.

It means that BoS has not supplied additional directional confirmation.

A missing or invalid structural analysis must not automatically receive a score of 50. Missing data must be identified separately and handled according to the Trend signal's data-quality requirements.

The proposed scoring values remain provisional pending historical validation.

### 14.6 BoS Component Weight

BoS receives a proposed weight of 30% within the Price Structure component.

The Price Structure component contributes 35% to the overall Trend score.

The effective BoS contribution to the overall Trend score is therefore:

35% × 30% = 10.50%

BoS receives the second-largest allocation within Price Structure because confirmed continuation provides meaningful evidence supporting the prevailing trend.

Its weight is lower than Market Structure because a continuation event should not outweigh the broader sequence of confirmed swing highs and lows.

Its weight is higher than CHoCH because a confirmed continuation event provides stronger directional evidence than an early warning of a possible reversal.

The 30% allocation is a design hypothesis rather than an empirically established optimum.

Historical validation must determine whether this allocation provides useful incremental information without causing the Trend score to become excessively dependent on individual breakout events.

### 14.7 Detection and Confirmation Requirements

BoS detection must follow these requirements:

1. Use confirmed swing highs and swing lows only.
2. Identify the prevailing Market Structure before classifying a structural break.
3. Use the appropriate structural boundary for the prevailing direction.
4. Require a completed closing price beyond the structural boundary.
5. Do not treat wick penetration as confirmation.
6. Prevent an already-consumed structural level from repeatedly generating the same event.
7. Preserve the chronological relationship between the structural level and the confirming price bar.
8. Suppress invalid or ambiguous events during structural transitions.

The implementation must use the existing price-structure analysis services through the established CalculationService and EvaluationContext architecture.

The Trend signal must not instantiate PriceStructureAnalyzer directly.

### 14.8 Event Persistence and Evidence

The BoS result must expose:

- BoS classification.
- Prevailing Market Structure.
- Direction of the confirmed break.
- Structural level that was broken.
- Price closing value that confirmed the break.
- Date of the structural level.
- Date of the confirming price bar.
- Confirmation status.
- Assigned score.
- Configured component weight.
- Explanation supporting the result.

The implementation must distinguish a newly confirmed BoS from a previously detected event.

Repeated evaluation of the same historical event must not create multiple independent continuation signals.

The event must be traceable to the confirmed structural level and the price bar that crossed it.

### 14.9 Required Unit Tests

Tests must cover:

- Bullish BoS following bullish Market Structure.
- Bearish BoS following bearish Market Structure.
- Bullish break against bearish structure classified as CHoCH rather than BoS.
- Bearish break against bullish structure classified as CHoCH rather than BoS.
- Closing price above a confirmed swing high.
- Closing price below a confirmed swing low.
- Wick penetration without a closing-price confirmation.
- Price closing exactly at the structural boundary.
- Unconfirmed swing levels.
- Missing swing levels.
- Insufficient historical data.
- Duplicate event suppression.
- Structural transition suppression.
- Correct directional score assignment.
- Correct neutral score when no confirmed BoS exists.
- Missing data distinguished from a valid neutral result.
- Correct component weight application.
- Deterministic results for identical inputs.

### 14.10 Historical Validation Requirements

Historical validation must evaluate:

- Frequency of confirmed bullish and bearish BoS events.
- Continuation performance following confirmed BoS events.
- False continuation signals.
- Performance across bullish, bearish, and ranging markets.
- Performance during market transitions.
- Sensitivity to pivot confirmation periods.
- Sensitivity to swing lookback periods.
- Sensitivity to structural confirmation rules.
- Incremental predictive value beyond Market Structure alone.
- Interaction with CHoCH events.
- Effect of the proposed 30% weight on the overall Trend score.
- Alternative BoS weights, including 20% and 25%.
- Out-of-sample performance.

Validation must determine whether BoS contributes meaningful information beyond the underlying Market Structure classification.

The evaluation must avoid counting the same structural event repeatedly and must prevent future information from influencing historical signal calculations.

### 14.11 Implementation Status

BoS detection is supported by the existing price-structure analysis architecture.

The following require implementation verification:

- Explicit BoS classification and confirmation.
- Directional scoring.
- Neutral scoring when no confirmed BoS exists.
- Separation of missing data from neutral results.
- Configurable BoS scoring weight.
- Complete evidence exposure.
- Integration into the Price Structure component score.

Historical validation remains pending.

The proposed scoring values and 30% weight must not be considered final until validation is complete.

## 15. Rule 3 — Market Structure: Change of Character (CHoCH)

### 15.1 Purpose

Change of Character (CHoCH) identifies a potential change in the prevailing directional behavior of the market.

It occurs when price breaks an established structural level in the direction opposite to the prevailing Market Structure.

CHoCH is used as an early warning that the existing trend may be weakening or transitioning.

Its purpose within CycleGuard is to identify potential deterioration in the prevailing trend before a fully established structural reversal occurs.

CHoCH does not independently confirm a reversal and must not automatically change the Market Structure classification.

### 15.2 What Constitutes a Change of Character

A valid CHoCH requires a confirmed structural level and a completed price bar closing beyond that level in the direction opposite to the prevailing structure.

**Bearish CHoCH**

A bearish CHoCH occurs when:

- The prevailing Market Structure is bullish.
- A previously confirmed higher low establishes the structural support level.
- A subsequent completed price bar closes below that higher low.

This indicates that the bullish sequence of higher lows may be weakening.

**Bullish CHoCH**

A bullish CHoCH occurs when:

- The prevailing Market Structure is bearish.
- A previously confirmed lower high establishes the structural resistance level.
- A subsequent completed price bar closes above that lower high.

This indicates that the bearish sequence of lower highs may be weakening.

A wick or temporary intraday penetration beyond a structural level does not constitute a confirmed CHoCH.

Only completed closing prices may confirm a structural break.

### 15.3 Why CHoCH Is Used in Trend Assessment

Market Structure describes the prevailing directional condition, while BoS identifies confirmed continuation in that direction.

Neither alone provides an explicit early warning when price begins violating the structural conditions supporting the existing trend.

CHoCH addresses this gap.

It identifies a structural break against the prevailing direction and provides evidence that the existing trend may be losing strength.

This information is important because a Trend indicator should not only recognize established trends and continuation events. It should also identify conditions that may precede a transition.

CHoCH therefore contributes early-warning information to the overall Trend assessment.

### 15.4 Difference Between CHoCH and BoS

BoS and CHoCH both identify structural breaks, but their meanings depend on the direction of the break relative to the prevailing Market Structure.

| Prevailing structure | Structural break | Classification |
|---|---|---|
| Bullish | Above previous swing high | Bullish BoS |
| Bullish | Below previous higher low | Bearish CHoCH |
| Bearish | Below previous swing low | Bearish BoS |
| Bearish | Above previous lower high | Bullish CHoCH |

BoS provides evidence of trend continuation.

CHoCH provides an early warning of possible trend deterioration or transition.

A CHoCH event must not be treated as a completed reversal. Subsequent confirmed structural evidence is required before Market Structure changes direction.

### 15.5 Proposed Scoring Rules

CHoCH uses the common 0–100 Trend scoring scale.

The proposed scoring rules are:

| CHoCH condition | Score | Interpretation |
|---|---:|---|
| Confirmed bullish CHoCH | 100 | Early warning of potential bullish transition |
| No confirmed CHoCH | 50 | No additional reversal warning |
| Confirmed bearish CHoCH | 0 | Early warning of potential bearish transition |

The score represents the direction of the potential structural change, not confirmation that the market has reversed.

For example:

- A bearish CHoCH during bullish Market Structure receives a score of 0.
- A bullish CHoCH during bearish Market Structure receives a score of 100.
- No confirmed CHoCH receives a neutral score of 50.

The neutral score means that no confirmed change-of-character event has been identified. It does not mean that the prevailing Market Structure is neutral.

Missing or invalid structural data must not automatically receive a score of 50. Missing data must be identified separately and handled according to the Trend signal's data-quality requirements.

The proposed scoring values remain provisional pending historical validation.

### 15.6 CHoCH Component Weight

CHoCH receives a proposed weight of 20% within the Price Structure component.

The Price Structure component contributes 35% to the overall Trend score.

The effective CHoCH contribution to the overall Trend score is therefore:

35% × 20% = 7.00%

CHoCH receives the smallest allocation within Price Structure because it identifies a potential directional change rather than confirming a completed reversal.

Its role is to provide an early warning without allowing a single countertrend structural break to dominate the overall Trend assessment.

#### Rationale for the 20% Allocation

The proposed allocation reflects three considerations:

1. Market Structure establishes the prevailing directional condition and therefore receives the greatest weight.
2. BoS provides confirmed continuation evidence and receives a greater weight than CHoCH.
3. CHoCH provides an early warning of possible deterioration but does not establish that a reversal has occurred.

Assigning CHoCH a weight greater than BoS could make the Trend score excessively sensitive to temporary countertrend movements.

However, assigning too little weight could cause CycleGuard to respond too slowly when the prevailing structure begins to deteriorate.

The proposed 20% allocation is intended to balance early warning sensitivity against the risk of false reversal signals.

The 20% allocation is a design hypothesis rather than an empirically established optimum.

Historical validation must compare the proposed allocation with alternatives, including 30% and 25%, while adjusting the BoS allocation so the Price Structure weights continue to total 100%.

### 15.7 Detection and Confirmation Requirements

CHoCH detection must follow these requirements:

1. Use confirmed swing highs and swing lows only.
2. Identify the prevailing Market Structure before classifying a structural break.
3. Identify the appropriate structural boundary opposite to the prevailing direction.
4. Require a completed closing price beyond the structural boundary.
5. Do not treat wick penetration as confirmation.
6. Prevent an already-consumed structural level from repeatedly generating the same event.
7. Preserve the chronological relationship between the structural level and the confirming price bar.
8. Suppress invalid or ambiguous events during structural transitions.
9. Do not automatically reverse the Market Structure classification following CHoCH.

The implementation must use the existing price-structure analysis services through the established CalculationService and EvaluationContext architecture.

The Trend signal must not instantiate PriceStructureAnalyzer directly.

### 15.8 Event Persistence and Evidence

The CHoCH result must expose:

- CHoCH classification.
- Prevailing Market Structure.
- Direction of the potential structural change.
- Structural level that was broken.
- Price closing value that confirmed the break.
- Date of the structural level.
- Date of the confirming price bar.
- Confirmation status.
- Assigned score.
- Configured component weight.
- Explanation supporting the result.

The implementation must distinguish a newly confirmed CHoCH from a previously detected event.

Repeated evaluation of the same historical event must not create multiple independent reversal warnings.

The event must be traceable to the confirmed structural level and the price bar that crossed it.

### 15.9 Required Unit Tests

Tests must cover:

- Bearish CHoCH following bullish Market Structure.
- Bullish CHoCH following bearish Market Structure.
- Bullish break during bullish structure classified as BoS rather than CHoCH.
- Bearish break during bearish structure classified as BoS rather than CHoCH.
- Closing price below a confirmed higher low.
- Closing price above a confirmed lower high.
- Wick penetration without closing-price confirmation.
- Price closing exactly at the structural boundary.
- Unconfirmed swing levels.
- Missing swing levels.
- Insufficient historical data.
- Duplicate event suppression.
- Structural transition suppression.
- Correct directional score assignment.
- Correct neutral score when no confirmed CHoCH exists.
- Missing data distinguished from a valid neutral result.
- Correct component weight application.
- Deterministic results for identical inputs.
- CHoCH does not automatically reverse Market Structure.

### 15.10 Historical Validation Requirements

Historical validation must evaluate:

- Frequency of bullish and bearish CHoCH events.
- Frequency of false reversal warnings.
- Frequency of successful subsequent structural reversals.
- Time between CHoCH and subsequent Market Structure confirmation.
- Performance across bullish, bearish, and ranging markets.
- Performance during market transitions.
- Sensitivity to pivot confirmation periods.
- Sensitivity to swing lookback periods.
- Sensitivity to structural confirmation rules.
- Incremental predictive value beyond Market Structure and BoS.
- Interaction with BoS events.
- Effect of the proposed 20% weight on the overall Trend score.
- Alternative CHoCH weights, including 25% and 30%, with corresponding BoS adjustments.
- Out-of-sample performance.

Validation must determine whether CHoCH provides meaningful early-warning information without generating excessive false reversal signals.

The evaluation must avoid counting the same structural event repeatedly and must prevent future information from influencing historical signal calculations.

### 15.11 Implementation Status

CHoCH detection is supported by the existing price-structure analysis architecture.

The following require implementation verification:

- Explicit CHoCH classification and confirmation.
- Directional scoring.
- Neutral scoring when no confirmed CHoCH exists.
- Separation of missing data from neutral results.
- Configurable CHoCH scoring weight.
- Complete evidence exposure.
- Integration into the Price Structure component score.
- Prevention of automatic Market Structure reversal following CHoCH.

Historical validation remains pending.

The proposed scoring values and 20% weight must not be considered final until validation is complete.