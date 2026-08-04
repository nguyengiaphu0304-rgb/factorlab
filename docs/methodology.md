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

## Walk-forward evaluation

Folds use one fixed training origin and strictly increasing training ends. Features must be available by
the decision instant. At least one calendar day separates decision and holding start, and the training end
must clear a one-day embargo before holding begins. Holding periods are ordered and cannot overlap. These
calendar-day rules are deliberately explicit; an exchange-calendar adapter is not implied.

Gross equal-weight return comes from a complete v0.2 report. One-way turnover is 100% for initial entry and
half the absolute weight change thereafter. The final fold includes 100% liquidation under the default
policy. Linear cost is `turnover * basis_points / 10_000`; gross, cost and net remain separate. Benchmark
return must cover the identical period and be available by the evaluation cutoff.

The default primary assumption is 10 bps with 0, 10 and 25 bps all reported. Paired fold net excess means
are bootstrapped with SHA-256-derived sample indices, a fixed seed, 1,000 samples and a 95% interval. Aggregate
claims are withheld below 30 folds. Bootstrap resampling describes this synthetic fold set only; it does not
correct selection bias, dependence, multiple testing, model instability, or invalid inputs.

## Claims not made

All returns are project-owned synthetic correctness fixtures. FactorLab therefore reports no historical
performance, alpha, Sharpe ratio, statistical significance, investability, or investment recommendation.
