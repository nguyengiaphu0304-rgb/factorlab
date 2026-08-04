# Interview guide

## Why not use a dataframe and `groupby().last()`?

“Last” is ambiguous unless ordering includes information availability. A dataframe can implement the policy,
but the policy must first be explicit, validated, tested at equality boundaries, and preserved in artifacts.

## Why hash future-ineligible records?

The result should reveal if someone removes an inconvenient restatement from the supplied dataset. Result
equality and dataset lineage answer different questions, so the report preserves both.

## Why `Decimal`?

Financial ratios can be computed with floating point, but exact decimal inputs make fixture behavior portable
and prevent binary representation noise from becoming a ranking tie-break.

## Biggest residual risk

Correct time joins do not make the universe representative. Survivorship, delistings, corporate actions,
vendor corrections and biased missingness remain milestone-level requirements before any return evaluation.

## Why refuse a portfolio return when one constituent is missing?

Dropping the missing name changes both the universe and denominator after observing data availability. That
can create survivorship bias. Returning `insufficient_evidence` makes the research limitation visible and
forces any future imputation rule to be explicit and versioned.

## Why purge and embargo each fold?

A chronological split alone does not prove that features were available when the portfolio decision was
made. The fold stores training, availability, decision, formation and holding boundaries separately and
fails if they cross. Calendar days are a transparent baseline; production research would need a versioned
exchange calendar.

## Why show gross, costs, net and benchmark separately?

Combining them hides which assumption drives a result. FactorLab makes turnover reconstructable from holdings,
reports every configured cost sensitivity, and pairs each fold with the same-period benchmark. The final exit
is charged explicitly rather than disappearing after the last observation.

## What does the bootstrap interval prove?

Only that deterministic paired resampling was implemented correctly for the supplied synthetic folds. It does
not prove independence, economic validity, causal alpha, robustness to multiple testing, or future performance.
