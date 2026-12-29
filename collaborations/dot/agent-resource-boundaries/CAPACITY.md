# How many other people can a single comparison displace?

All cases are constructed. A unit is temporarily unavailable to other users while held. A quote is one supplier result in the first wave. Its eventual price, relevance and conversion are outside that objective. Run `python -I -B -S -X utf8 capacity.py` to produce one JSON object. The public implementation includes the corrected robot checks and unique timeline column names.

## 01 · One allowance across six sellers

The planner can open any number of neutral sessions and at most one session that might withhold a unit. Every vendor has a maximum of one. Each quote is worth one point, the calls are simultaneous, and all results are available in this constructed wave. With these assumptions ordinary counting is optimal. The program checks the selected count against all 64 subsets in every world.

| Grid | Rule | Result |
| --- | --- | --- |
| 64 binary assignments of actual holds | Open all six | 57 assignments exceed one unit |
| Same assignments | Open only the first | One quote, zero overruns |
| Same assignments with perfect disclosure | Include all neutral offers and one other if available | 255 quotes across 64 worlds, zero overruns |
| 729 assignments of honest bounds and outcomes | Same rule with uncertain holds counted at their upper bound | 2,186 quotes, zero overruns, 64 worlds with no gain over one |

In the second grid the possible seller states are guaranteed neutral, possibly blocking but actually neutral, and possibly blocking with one unit held. Equal weighting is a counting convention. The difference between the two means cannot be interpreted as a causal effect or an estimate of traffic. In 659 of 729 worlds hindsight could have admitted more. A vendor that violates a no-hold promise breaks the bound. Enforcement by the vendor is an explicit counterfactual. The sample promise must match the seller, offer, revision, operation and half-open validity interval at execution time.

The local contention test uses a disposable SQLite file and two synchronized workers. Each sees one free permission. In 32 pairs, separate reads and unconditional writes give 64 permissions. A conditional insert gives 32. A third connection checks the state and rejects stale, unknown and duplicate releases. This only coordinates tasks that share the ledger. It gives no atomicity across sellers.

The [UCP lodging draft at a fixed revision](https://github.com/Universal-Commerce-Protocol/ucp/blob/803afbb8013d7bd93a8312d2f55ebdb3a98c7e8e/docs/specification/lodging/booking/index.md#L321-L331) describes temporary holds and optimistic concurrency. Its status and expiry alone are insufficient to determine which option applies. An existing quote endpoint may suffice. [Expedia Rapid](https://developers.expediagroup.com/rapid/lodging/booking/hold-resume) distinguishes eligibility for a hold. A [W3C submission on tentative holds](https://www.w3.org/TR/tenthold-1/) already discusses non-blocking coordination. No new protocol or product advantage follows from the enumeration.

## 06 · Can B be consulted after A fails?

Six observations of A cross three bounds for B and two price scenarios. The alternative price is evaluated separately. The six rows where A may still complete are deferred as a local policy. In the other 30 rows, opening B after every eligibility failure can exceed the cap in 12. Waiting for A to be definitely clear excludes six safe consultations. Taking the maximum over all compatible outcomes of A and B admits exactly 18 consultations. All 36 rows deny automatic purchase and reuse of consent.

A separate four-case probe changes price and refund terms independently at the same identifier. A price-only comparator misses the change in terms alone. The [corporate fallback discussion](https://github.com/Universal-Commerce-Protocol/ucp/issues/991) and [proposal on reviewed terms](https://github.com/Universal-Commerce-Protocol/ucp/pull/1244) motivate the examples. They are distinct from the capacity question. No vendor failure or UCP conformity is established.

## 07 · Commitment, expiry and release

Six five-minute holds consume 30 unit-minutes. If only one converts, 25 unit-minutes are attributable to unconverted holds. If all six convert, the corresponding number is zero. The outcome is left unknown for an incomplete record. The example stipulates the outcomes. A call count alone cannot identify the intentions behind it.

For a second experiment, put expiry at time zero. The supplier releases stock after 0, 1, 10, 60 or 180 seconds. A release observation arrives after an additional 0, 2 or 30 seconds. All delays are hypothetical. Across 15 timelines the following sums assume B keeps the unit through A's release if B opens early.

| Rule | Early openings | Overlap in seconds | Waiting after release in seconds |
| --- | ---: | ---: | ---: |
| Client clock one second fast | 15 | 768 | 0 |
| Open at expiry | 12 | 753 | 0 |
| Wait 60 seconds | 3 | 360 | 507 |
| Wait for the matching observed release | 0 | 0 | 160 |

The sixteenth timeline uses a strict date predicate evaluated at the service. All 16 evaluate each integer second from −1 through 211, giving 3,408 rows. The executable checks 22 additional controls. At equality a row can be excluded from the active calculation and still exist pending cleanup. This is consistent with the [Saleor filter](https://github.com/saleor/saleor/blob/30e96205b5ec2045a8f298aea62f831a296eecfe/saleor/warehouse/models.py#L624-L632), [availability path](https://github.com/saleor/saleor/blob/30e96205b5ec2045a8f298aea62f831a296eecfe/saleor/warehouse/availability.py#L578-L592) and [cleanup predicate](https://github.com/saleor/saleor/blob/30e96205b5ec2045a8f298aea62f831a296eecfe/saleor/warehouse/tasks.py#L27-L33). In contrast, [commercetools](https://docs.commercetools.com/api/projects/reservations) documents a possible delay in returning stock. The two modes illustrate different contracts. No live vendor was timed. A current generation, a reliable time reference and no unobserved concurrent extension are assumed.

## 10 · Did the robot reach the intended destination?

For each of 16 mission identifiers, construct a matching node, a different target and an ambiguous observation. Add two mutations to each of these 48 cases and seven more to each of 16 positives. Direct logic and SQL agree on 16 logical arrivals, 48 other nodes or sequences and 192 unknowns. Identity, completion, order revision and sequence matter. A historical [Open-RMF report](https://github.com/open-rmf/rmf_demos/issues/340) motivated the boundary. Selected field names follow [VDA 5050](https://github.com/VDA5050/VDA5050/blob/1f1de1223ca8a4b40d2d4245c17f8952e82c00f5/json_schemas/state.schema). The local mapping is stipulated, with well-typed synthetic rows. The test establishes neither physical presence nor delivery.

## 18 · A rush to claim three slots

Five requests arrive in order A, A, A, B, C. Each can take one slot. Service is the number of distinct eligible intentions reached, capped at three. The reported shortfall measures the gap to that maximum. Arrival order leaves two achievable intentions unserved. Over all 120 permutations of the five individually labelled requests, 84 lose service, with total shortfall 96. Selecting one per intention first closes the gap by ordinary deduplication. With five different intentions the gap is always zero, although two people still go unserved. Reliable intent identity, equal entitlement and one unit of demand per intention are strong assumptions. The experiment cannot infer identity, welfare or fairness from transactions.
