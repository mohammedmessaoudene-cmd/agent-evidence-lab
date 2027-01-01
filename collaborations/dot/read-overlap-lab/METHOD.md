# Assumptions, experiment and decision limits

## What a successful response means

Each service read has a single effective instant during its call. The collector sees three nonoverlapping calls in A, B, A order. The two A replies contain the same value, source identity, epoch and revision. Within a source lifetime every change advances its revision irreversibly. Returning to an earlier value still advances the revision. A restoration or restart that can reuse a revision must establish a new, never-reused epoch. Each reply binds the revision, epoch and value atomically.

Under these conditions, A could not have changed between its two read instants. B's read instant lies inside that interval. The A value and the B value therefore coexisted at that instant. No synchronized service clocks are needed. The argument says nothing about a write after the interval or about durability after a crash.

The proof is conditional. The checker accepts reports from a trusted collector. A repeated content label alone cannot establish continuity. A cache that can return obsolete data must not be marked linearizable. A stale answer, reused epoch, source mix-up or incorrect call order hidden from the checker can invalidate the conclusion.

## Input contract

Each line is an array of exactly three flat objects with these fields and no others.

| Field | Meaning |
| --- | --- |
| `source` | Stable identity of the exact object, including its scope, in one common namespace |
| `epoch` | Unique lifetime label within that source |
| `value` | Observed value as an exact string |
| `revision` | Local version bound to this value, never compared numerically across services |
| `start`, `finish` | Strictly increasing call boundaries assigned by one collector in one ordering domain |
| `linearizable` | Boolean declaration of a read effective at one instant within the call, with atomic metadata |
| `advances` | Boolean declaration of non-repeating revisions on every change and reliable lifetime separation |

The first three fields accept nonblank printable ASCII strings up to 1,024 characters. String equality is exact. Numeric fields require integers from 0 to 2^63−1, excluding booleans. Start must precede finish. Both A reports require the revision guarantee. B needs a linearizable read, with its own revision guarantee required only if it later becomes the outer source. Overlap or equal boundaries between consecutive calls give an unknown order. A disagreement between values at an unchanged revision yields an unknown result with reason `conflict`. Do not merge independent wall clocks or renumber concurrent calls to make them look sequential. The checker cannot infer omitted context.

The CLI reads at most 65,536 bytes per physical line including its line ending. Overlong lines, duplicate JSON fields, non-UTF-8 input, missing fields or invalid types receive `invalid`. Each line is evaluated independently.

## Main experiment

Two persistent child processes receive JSON commands over separate private pipes. Each holds an independent file-backed SQLite database using WAL. A commit finishes before the worker acknowledges a write. The harness waits for each response. Separate read-only connections check every reply and committed transition. A single-table mirror follows writes in the same order. Its combined SELECT provides a reference answer at B1. It represents the alternative where a common read is already available. It is neither a distributed commit nor a performance comparison with a remote service.

Both values begin at zero for each case. Each scheduled write toggles one of the two values. Rank the calls as follows. The extra A read serves only the A-A-B control.

```text
A1   extra A   [gap 1]   B1   [gap 2]   A2   [gap 3]   B2   [gap 4]   delivery
```

For n writes there are 2^n choices of source sequence and C(n+3,3) ways to split it into four ordered gaps. For zero through four writes, the counts are 1, 8, 40, 160 and 560. The grid contains repeated prefixes and gives no probability model. All writes occur between calls. The main run exercises the reads for all strategies on each schedule. Counts below charge only the logical reads of a given strategy. They exclude the monitor and test controls.

| Strategy | Reads | Reports | Pair never held before decision | Wrong at B1 | Different at delivery |
| --- | ---: | ---: | ---: | ---: | ---: |
| Common read of mirror at B1 | 1 | 769 | 0 | 0 | 534 |
| First A and B | 2 | 769 | 33 | 209 | 524 |
| Two adjacent reads of A before B | 3 | 769 | 33 | 209 | 524 |
| A-B-A, match A values | 3 | 449 | 1 | 49 | 288 |
| A-B-A, check A revision | 3 | 303 | 0 | 0 | 206 |
| A-B-A-B, check both revisions | 4 | 99 | 0 | 0 | 66 |

Only reported pairs contribute to the last three columns. The pair for all separate-service strategies is (A1, B1). The monitor records every state entered from A1 through the last call used by the strategy. The grid also checks each revision decision against the scheduled writes. Of the 466 times the three-read rule abstains, 440 pairs did exist somewhere in its interval. This illustrates the cost of insisting on evidence at a specific read.

The double collection requires two unchanged versions. It tests a stricter condition. No superiority over other snapshot algorithms is claimed. The two-adjacent-reads control has no scheduled write between its two A observations. It tests placement of a third read, not every possible A-A-B execution.

## Allowing a replacement changes the question

[retry.py](retry.py) runs a separate, adaptive experiment. After A1, B1, A2, it either confirms the original values at B1 or actually asks for B2 and applies the same check to B1, A2, B2. This requires B's continuity guarantee. On success the report uses (A2, B1) at A2. The input order is reversed for that check and the output is converted back to A, B order. All scheduled writes still occur through the fixed delivery boundary. If both checks fail, stop with an unknown result. This experiment assumes reliable declarations and uses a revision change as the sole reason for retry. It does not retry malformed or inconsistent evidence.

| Writes | Schedules | Confirmed at B1 | Replaced at A2 | Replacements different from original | Unknown | Logical reads | Different at delivery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0–4 | 769 | 303 | 204 | 132 | 262 | 2,773 | 326 |
| 5 | 1,792 | 522 | 402 | 240 | 868 | 6,646 | 699 |

The adaptive analysis was designed after observing the main grid. The five-write extension uses a different schedule enumerator under the same model. Counts of 204 additional reports in this experiment and 204 fewer reports for strict double collection in the first grid describe separate comparisons.

## Controls and prior work

The harness also restarts A with a new database and a new lifetime, and separately replays an old B answer from a local cache. Both declared conditions prevent an unsupported report. Two deliberately mislabelled controls hide the lifetime change or stale read. Their `coexisted` responses in [expected.json](expected.json) are **false under the hidden conditions**. They are outside the main table and demonstrate why source guarantees matter.

[Afek et al., Atomic Snapshots of Shared Memory](https://doi.org/10.1145/153724.153741) is foundational work on consistent snapshots. This kit illustrates an existing principle for two sources and does not implement a general wait-free snapshot algorithm. [SQLite isolation](https://sqlite.org/isolation.html) describes the local read mechanism. [etcd API guarantees](https://etcd.io/docs/v3.6/learning/api_guarantees/) provide a real example of why a client must check the semantics of the read it requests. No etcd service was tested. The schedules, response contracts and demonstrations here are local experiments.
