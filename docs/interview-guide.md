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
