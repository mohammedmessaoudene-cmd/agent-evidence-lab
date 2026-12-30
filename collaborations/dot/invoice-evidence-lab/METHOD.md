# Decisions, explanations and the price of one more read

**Question.** Which part of a contract must an assistant retrieve to determine an invoice match, and which part must it retrieve to explain the first failure? This is an exhaustive calculation on a chosen finite model. The examples informed the design. There is no held-out sample or statistical estimate.

## 1. Contract and assumptions

A single order line contains ten one-euro pieces, delivered in lots of six and four. The buyer accepts x in the first and y in the second. All other pieces are rejected. Let a = x + y. The amount q ranges from 1 to 10 euros. Identifiers, invoice targets, currency and prior conditions are valid. There are no earlier invoices, price adjustments, tolerances, taxes, fees or existing holds. An invoice targets either a line or the only schedule, which covers 100% of value. Each profile uses a fresh dossier.

The [draft receipt rule](https://github.com/KomalSrinivasan/ucp/blob/db5244801ecee17e4c80a72637a1c27dd000b7d2/docs/specification/shopping/extensions/b2b-reconciliation.md#L132-L151) treats the receipt as complete when the quantities accepted and rejected account for the order. Complete accounting does not imply complete acceptance. Under the [ordered checks](https://github.com/KomalSrinivasan/ucp/blob/db5244801ecee17e4c80a72637a1c27dd000b7d2/docs/specification/shopping/extensions/b2b-reconciliation.md#L153-L203) and [amount calculation](https://github.com/KomalSrinivasan/ucp/blob/db5244801ecee17e4c80a72637a1c27dd000b7d2/docs/specification/shopping/extensions/b2b-reconciliation.md#L205-L248), these assumptions reduce to the following outcomes.

| Target | First test | Remaining check |
|---|---|---|
| L, line | If a = 0, return `trigger_occurred` | If q > a, return `quantity_match`. Otherwise the q units at the agreed price match. |
| I, immediate schedule | Always due | If q differs from a, return `amount_match`. Otherwise match. |
| F, full acceptance schedule | If a < 10, return `trigger_occurred` | If q differs from 10, return `amount_match`. Otherwise match. |

The schedule invoice has no billed-quantity field. The line invoice uses q units by construction. These are distinct contracts yielding a common observable summary. An unknown target in this experiment means the reader has lost information about one of these three options. It does not mean the actual contract has an unrecognized trigger type.

## 2. What the summary determines

Each of the 7 × 5 × 10 summaries has three completions. For every nonempty subset of completions and each goal, report an answer only if all surviving completions agree. Otherwise return a pair with different answers. Testing seven subsets and two goals yields 4,900 checks on the same 350 summaries. The binary goal collapses all first failures into one value.

| With all three targets possible | Summaries |
|---|---:|
| All fail but the first check differs | 175 |
| Both a successful and a failed match are possible | 174 |
| All match | 1 |

When q > a, all three fail. For a = 0, the line and F both fail at the trigger, while I fails on the amount. For a > 0 and q > a, the three reasons differ. For q ≤ a, the line matches. If a < 10, F fails. If a = 10 and q < 10, I fails. Only a = q = 10 gives consensus on the exact outcome. The 175 cases with q > a follow by summing 10 − a across the 35 lot splits.

A simplified quantity-only filter accepts when q ≤ a, using the one-euro price to infer units even for schedules. It agrees on 735 profiles, passes 315 that fail, and rejects none that match. All 315 disagreements occur on schedules. This is a negative control. It is not a test of Oracle Payables, whose [matching documentation](https://docs.oracle.com/cd/A60725_05/html/comnls/us/ap/point04.htm) describes checks against accepted quantities among other controls.

## 3. Cost model

Charge nothing for an answer already determined. Otherwise allow one complete contract read, or binary reads of the predicates “Is the target L?” and “Is the target F?”. Both predicates must return a reliable answer for all three targets. The F predicate is false on L by definition. All three completions receive equal weight within every summary. Prices are abstract units, with no allowance for latency, disclosure cost or source verification.

For every unresolved summary, a direct read costs one lookup on each of three profiles. A binary test isolates one target. If the remaining two outcomes agree, the three profiles each cost one read. Otherwise the isolated target costs one read and the other two cost two each. Thus the sum is either three or five. Enumerating the two first questions finds the exact binary minimum. When only I differs, neither allowed question isolates I. Adding “Is it I?” would change that result.

| Strategy with immediate stopping | Binary verdict, total reads | First result, total reads | Worst per profile, verdict / result |
|---|---:|---:|---:|
| Direct when needed | 522 | 1,047 | 1 / 1 |
| L first | 588 | 1,727 | 2 / 2 |
| F first | 804 | 1,679 | 2 / 2 |
| Choose binary order from the visible summary | 522 | 1,661 | 1 / 2 |

For the exact result, 42 summaries cost three binary reads across their profiles, 307 cost five and one costs zero. If the service exposes the trigger only after proving a schedule exists, the L-first column is the available binary policy. Under that restriction the order cannot be optimized. When the contract is already in memory, neither strategy needs a lookup.

At a direct price of one, direct reading ties or wins. If one must choose a single strategy for the entire grid, direct and adaptive binary costs are equal at 1,661/1,047 per direct read for the exact task. The worst-case threshold is two. For a reader that can choose per summary, compare the direct price to one or five thirds depending on the partition. With a price of 1.5 the mixed policy costs 1,507.5, versus 1,570.5 for always using the conditional direct strategy and 1,661 for adaptive binary alone. At price two, adaptive binary costs 1,661 versus 2,094 for direct. These comparisons use the same free stopping rule. Changing the weighting or the available predicates can reverse a ranking.

## 4. Scope and reproducibility

The method is related to [certain answers on incomplete data](https://homepages.inf.ed.ac.uk/libkin/papers/aij.pdf) and [equivalence class determination](https://papers.nips.cc/paper_files/paper/2010/hash/1e6e0a04d20f50967c64dac2d639a577-Abstract.html). The contribution is the finite worked comparison and its executable examples. No new general decision algorithm or protocol is claimed.

The script compares the decision table to a second implementation of the ordered checks and verifies every stopping point and witness. These implementations share the same interpretation of the draft. A specification change or an independent implementation can challenge that interpretation. Extraction and execution instructions are in [README.md](README.md).
