# Methodology and data model

## Time semantics

`event_at` is when the observation economically applies. `available_at` is the earliest instant the research
process could have consumed it. Eligibility requires both timestamps to be at or before `as_of`. A revision
published later is real information for a later snapshot but cannot revise an earlier decision.

## Factor

Book-to-market is `book_equity / (close * shares_outstanding)`. Inputs are positive finite decimals with at
most eight fractional places. Scores are quantized to eight places only after division and ranked descending,
with normalized security ID as a deterministic tie-break.

## Missingness and denominator

Missing inputs do not disappear. They produce a structured exclusion and remain part of input lineage. Fewer
than three eligible securities produces `insufficient_evidence`; the scores remain available for debugging but
must not be interpreted as a credible cross-sectional research result.

## Claims not made

The fixture has no returns. FactorLab therefore reports no alpha, Sharpe ratio, statistical significance,
portfolio performance, or investment recommendation.

