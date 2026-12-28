# Result of the prospective review check on cmcp #851

The [protocol published on November 21, 2026](https://github.com/mohammedmessaoudene-cmd/agent-evidence-lab/pull/13) predicted agreement between P02 and SQLite on the latest formal review for each of two named reviewers on the observed head. The target reviewer, `noah-ing`, subsequently approved the final head. The two readers agreed on both review IDs and states.

The [pull request](https://github.com/agentrust-io/cmcp/pull/851) merged on December 13 at 18:49:39 UTC according to the GitHub REST field `merged_at`. Its final head was `bf5cf0490fa7a82997d929f7149bf7deb1a34d7e`. The merge commit was [`48ee95fe`](https://github.com/agentrust-io/cmcp/commit/48ee95fef1b09e2a322f9b5237eed397c61d3bd3).

| Reviewer | Frozen decision on the November head | Decision on the final head |
| --- | --- | --- |
| `noah-ing` | [Changes requested, 5987628676](https://github.com/agentrust-io/cmcp/pull/851#pullrequestreview-5987628676) | [Approved, 6231539329](https://github.com/agentrust-io/cmcp/pull/851#pullrequestreview-6231539329) |
| `drk-ram` | [Approved, 5967309163](https://github.com/agentrust-io/cmcp/pull/851#pullrequestreview-5967309163) | [Approved, 6205295516](https://github.com/agentrust-io/cmcp/pull/851#pullrequestreview-6205295516) |

The target approval was submitted on December 7 at 23:38:03 UTC. It meets the frozen rule. The [November 24 change request](https://github.com/agentrust-io/cmcp/pull/851#pullrequestreview-6031669661) belongs to a different head. Both frozen reviews were still present with their original fields.

## Evidence and reproduction

On December 28, the GitHub connector read the [pull request](https://api.github.com/repos/agentrust-io/cmcp/pulls/851) and [review list](https://api.github.com/repos/agentrust-io/cmcp/pulls/851/reviews?per_page=100) twice. The projected fields matched across the reads. The [local projection](observed.json) holds 18 reviews. Four approvals match the final head. Each named reviewer has one eligible decision on that head. Ordering multiple decisions by the same reviewer on this head remains untested. The projection replaces other account names with `OTHER`. The public review links still identify the reviewers. The GraphQL aggregate review decision is recorded as `null` because the capture used REST.

From a checkout of this repository, prepare the pinned dependencies as described in the [P02 instructions](../../../projects/P02_corrections/README.md). Use CPython 3.11 and Node on the command path. Run from the repository root.

```sh
python -I -B -S collaborations/dot/p02-prospective-review-observation/replay_851.py
```

The replay checks the frozen input, the observation and four source files against pinned identities. It selects formal reviews by account and exact commit. The Python engine applies the corrections. The Node peer produces two local test receipts, which the engine checks. A separate SQLite query computes the latest review by time and ID. The expected output contains one qualifying event, `6231539329`, and the two decisions in the table.

The result concerns one public pull request observed after a published prediction. The test identities are local. The project has no evidence of upstream P02 use or of an advantage over SQLite. The review links permit an independent check of the underlying events.
