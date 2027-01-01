# Rank Window Check 1.0.0

Can a search assistant name **everyone tied for first** before reading the last page? This Python tool checks two ranked prefixes under reciprocal rank fusion. It can request more results, certify a complete winning set under stated assumptions, or ask the caller to restart after a version change.

[French guide](LIRE.md) · [Method, limits and references](METHOD.md) · [Recorded run](observed.json) · [License](LICENSE)

## A tie that changes the answer

Two searches return B, A and C, A. On those windows A wins. Continue each ranking by one item to get B, A, C and C, A, B. Now B and C tie for first and A falls behind. The shorter answer was correct for the windows alone. A client that promises the complete-list answer must distinguish these questions.

## Run locally

Use CPython 3.11 with the bundled help topics and SQLite FTS5. Run from this directory. No network, account, or package install is required. The experiment creates temporary databases and does not import any user files.

```powershell
Get-Content examples.jsonl | python -I -B -S -X utf8 window.py
python -I -B -S -X utf8 lab.py
```

In a POSIX shell, use `python3 -I -B -S -X utf8 window.py < examples.jsonl` for the first command. Compare its six responses with [expected.jsonl](expected.jsonl). The lab prints a JSON report and exits with an error on an invariant failure. The recorded corpus digest and versions allow comparison with [observed.json](observed.json). A different Python installation can contain different documentation.

## Interface

Send one UTF-8 JSON array per line. Each array has exactly two objects like those in [examples.jsonl](examples.jsonl).

- `snapshot` is a nonblank string identifying a **shared, stable read view**. Each provider must commit to the same view across all pages and both lists. A shared label alone cannot enforce this. The lab uses a database transaction.
- `ids` is the entire ranked prefix from rank one, not just the new page. Use unique, nonblank string identifiers in a common namespace. Use a deterministic order, with no gaps. Lists may differ in length and membership. Identifiers and snapshot labels have a limit of 1,024 Unicode code points each. Equality is exact, including case and whitespace.
- `end` is a boolean. Set it to true only with evidence of exhaustion. False permits an empty remainder. No field may be repeated or added. The CLI accepts up to 1,048,576 bytes per physical line including its line ending.

| State | Action |
| --- | --- |
| `complete` | Read `top`, the sorted set of all winners. An empty array means both lists ended empty. |
| `more` | Extend unfinished prefixes in the same view or limit the claim to the visible window. |
| `restart` | The two labels disagree. Start over on one view. |
| `invalid` | Correct the input. No ranking decision was made. |

There is no persistent session. The caller is responsible for snapshot consistency, prefix continuity, matching identities, and reliable end flags. Consistent but incorrect metadata can lead to an incorrect conclusion. Apply the checker only to the two unweighted ranked lists described in [METHOD.md](METHOD.md).

## Recorded experiment

On 40 selected pairs of search terms, the first page of two rows per index gave a different winning set from the full lists in four cases. The checker agreed with the exhaustive answer in all 40. With identical pagination it required 92 page requests delivering 184 identifiers. Exhaustive pagination required 1,225 requests delivering 2,334 identifiers. The lab continued reading after each stopping point to check the answer. A system able to fetch an entire list in one call can instead make just two such calls per query.

These counts do not measure latency, compute savings, relevance or user demand. The two related indexes and the chosen queries make this a local compatibility test. No external search service was evaluated.

Mohammed Messaoudene directed this work. AI assistants contributed to design, code, analysis, documentation and review. No independent human peer review is claimed. [Citation metadata](CITATION.cff).
