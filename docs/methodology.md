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

For returns, membership intervals are half-open: `effective_from <= formation_date < effective_to`.
Membership must also have been announced by `evaluation_as_of`. Ordinary total return is
`((end_price * split_factor) + cash_dividend) / start_price - 1`. A delisting return is an explicit
terminal alternative. Missing terminal evidence blocks the equal-weight aggregate instead of shrinking
its denominator.

## Claims not made

The fixture has no returns. FactorLab therefore reports no alpha, Sharpe ratio, statistical significance,
portfolio performance, or investment recommendation.
