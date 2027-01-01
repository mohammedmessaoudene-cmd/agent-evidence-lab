# What can an incomplete ranking establish?

## Score and stopping condition

For a document at one-based rank r, add 1/(60 + r). Sum over the two lists containing it, with exact rational arithmetic. A document absent from a finished list gets zero from it. The result sought is every document tied at the greatest positive score.

Let L(x) be the score from the prefixes. For each unfinished list of length k in which x is absent, add 1/(61 + k) to L(x) to obtain U(x). No later occurrence can add more. A completely unseen document can score at most the sum of those next-rank contributions across all unfinished lists.

1. If the prefixes are empty, wait for both ends before reporting an empty result.
2. Let b be the largest observed score. Ask for more if the unseen bound reaches b, or if any observed nonleader has U(x) at least b. Equality matters.
3. If observed leaders are tied, ask for more if any could still increase. Otherwise return all leaders.

If the test stops with a unique leader, its score cannot decrease and every competitor finishes strictly below its current score. When it stops with a tie, all winning scores are fixed and no outsider can join. These sufficient conditions make no claim of minimum cost. A more informative interface can stop sooner. The method assumes complete, consistently ordered prefixes of a common read view. It does not validate providers' claims.

## Experiment

[lab.py](lab.py) builds two real SQLite FTS5 tables locally using all topics from the installed CPython help system. One uses unicode61 and one uses porter with unicode61. The help text is not distributed here. Each line of [queries.txt](queries.txt) is an OR query over quoted terms. The forty designed queries are not traffic samples. Order is BM25 ascending, then topic key in binary order. Retrieval uses two rows per request with LIMIT and OFFSET in a single read transaction per query. Only a short page proves exhaustion, so the count includes a final empty page for an even list length. Each round requests one page from each unfinished source.

The baseline reads to exhaustion under the same rules. A separate unpaged SELECT for each list checks page continuity. An integer cross-product calculation on the unpaged lists finds the reference winners without calling the stopping rule. Oracle reads are excluded from both page counts. Reading all rows in one request per source would take 80 requests for this workload. SQLite may repeatedly rank or scan rows to serve a page. Early stopping in pages need not be faster.

On the recorded installation the first-page discrepancies occurred for `expression evaluation`, `float numeric`, `file open` and `syntax errors`. Three full answers involved ties. The checker stopped before exhaustive pagination on 40 queries. Versions, source digest and per-query counts appear in [observed.json](observed.json). The digest is SHA-256 over sorted key and text pairs serialized as compact UTF-8 JSON with non-ASCII characters preserved.

## Separate controls

The small enumerator tests all 16 distinct partial permutations of three identifiers, including the empty list, paired in both roles. It checks 4,225 combinations of full lists and prefix observations. A full prefix may have an unconfirmed end. Every definitive result is compared with its full-list answer. This is a finite test in addition to the argument above.

In a separate constructed two-connection test, SQLite WAL allows a writer to replace the sole matching document in both indexes in one commit. A reader spanning the commit in one transaction sees the old document twice. Two read transactions straddling the commit instead see different sole matches. The unchecked merge declares a tie that never existed in either snapshot. Distinct epoch labels make the checker request a restart. Each label is read with the results in the same transaction. This control does not show that independent remote services can supply a shared snapshot.

## Background

- [Cormack, Clarke and Büttcher, SIGIR 2009](https://doi.org/10.1145/1571941.1572114) introduced reciprocal rank fusion.
- [Fagin, Lotem and Naor, Optimal Aggregation Algorithms for Middleware](https://arxiv.org/abs/cs/0204046) describes early stopping by score bounds. This kit is an application of established ideas.
- [Elastic RRF reference](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) describes a bounded ranking window. Its product is not tested here.
- [SQLite FTS5](https://www.sqlite.org/fts5.html) and [SQLite isolation](https://www.sqlite.org/isolation.html) describe the local mechanisms used here.
