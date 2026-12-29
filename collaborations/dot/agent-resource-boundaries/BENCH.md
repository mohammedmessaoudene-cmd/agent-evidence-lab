# Choosing measurements on a synthetic electronics bench

SPDX-License-Identifier: MIT

Run `python -I -B -S -X utf8 bench.py` with Python 3.11. The script uses the standard library and writes one JSON object to standard output. Its six keys correspond to the experiments below. The program checks its invariants even under `-O`. All cases are deterministic. The numbers describe a model with stipulated costs, timing and outcomes. They provide no estimate of field performance or adoption.

## 08 · Can a reserved bench be used?

A job needs a bench, a probe, a processor and a license. In each of the 16 possible availability states, the sequential policy takes resources in that order. A failed attempt releases its holds after five minutes. The preflight policy first checks the snapshot, then uses the same sequential procedure if everything looked free. The atomic policy grants the whole set against current availability. Each policy gets one attempt.

With a stable snapshot, all three start one job. Sequential acquisition wastes 35 bench minutes. Preflight and atomic acquisition waste zero. In the 64 cases where exactly one resource changes state after the snapshot, the sequential, preflight and atomic policies waste 140, 15 and 0 minutes respectively. They start 4, 0 and 4 jobs. Preflight misses all four releases that make the full set available. A scheduler that already grants the full set atomically covers this case. A real evaluation needs reservation and release timestamps and the actual time to unwind a partial hold.

## 09 · Which probe should run next?

One of eight channels is faulty. Each channel is the hidden target once. A probe mask selects channels by bit position, starting at bit zero. The ideal response is 1000 mV when the group contains the fault and 0 mV otherwise. The meter adds 600 mV. A zero-input reference estimates that offset. The decision threshold after subtraction is 500 mV. Only the meter callback sees the target. A singleton candidate set yields a diagnosis. Otherwise the policy abstains.

The standard probes are `0x0f`, `0x03`, `0x30` and `0xaa`. Each probe and the reference cost one second and one synthetic credit. Both policies stop upon identification and skip unaffordable probes. The adaptive policy minimizes the difference between the two candidate counts, breaking ties by time, price and mask. This favors information gain under a uniform prior and a reliable binary response. It can spend too much on a balanced split.

The fixed policy uses one order for all targets. The program evaluates all 24 orders on the nominal wiring model, or 120 with a fifth probe. It minimizes false decisions, maximizes correct decisions, then minimizes total seconds and credits. The chosen order stays fixed when the meter is perturbed. This gives the fixed policy full knowledge of the model and the balanced case mix, with no knowledge of the individual target.

| Case | Adaptive correct / wrong | Fixed correct / wrong | Total seconds, adaptive / fixed |
| --- | --- | --- | --- |
| Standard, 4 seconds and 4 credits per case | 8 / 0 | 4 / 0 | 32 / 30 |
| Short, 3 seconds and 4 credits | 0 / 0 | 2 / 0 | 24 / 24 |
| Costly, `0x0f` costs 3 credits | 4 / 0 | 4 / 0 | 30 / 30 |
| Extra probe `0xcc` | 8 / 0 | 8 / 0 | 32 / 32 |
| No reference | 1 / 7 | 1 / 7 | 24 / 16 |
| Additional 600 mV drift after reference | 1 / 7 | 1 / 7 | 32 / 24 |

The remaining cases are abstentions. The standard comparison uses equal time ceilings. The adaptive policy takes two more probes in total, so `probes_saved_vs_fixed` is −2. The fixed order can stop early on some channels. With the extra probe, three fixed masks give unique signatures for all eight channels. Under drift, every reading crosses the threshold and both policies confidently select the same channel for every target. A real test needs a held-out fault history, measured probe times, repeatability checks and a way to detect drift.

## 11 · What happens when a license changes hands?

Two CAD jobs compete for two processors and one license. The four cases cross the free or occupied state at the last poll with the state at dispatch. The quota permits both starts. The periodic policy permits as many starts as the last count allowed. Atomic allocation grants a processor only with a live license. A failed start costs ten processor minutes. The waiting count includes every job that remains unfinished at the end of this single dispatch round.

The quota, periodic and atomic policies complete 2, 1 and 2 jobs and waste 60, 10 and 0 processor minutes respectively. The periodic policy can miss a release or launch against an obsolete count. Native joint allocation suffices under these assumptions. A field test would need actual checkout failures, queue delays and the cost of a failed launch.

## 12 · How much energy does an accepted result cost?

Eight jobs can run early for 10 J or late for 6 J. Four jobs fail the same acceptance test when run late. A failed first attempt gets one retry in the next occurrence of the other window. The windows recur. The model leaves waiting time and deadlines out of the objective. The early policy starts immediately. The shift policy chooses the cheaper window. The risk-aware policy starts early only when the signal predicts a late failure. The program checks that each policy delivers the same set of accepted jobs within a scenario.

With a perfect signal, early, shift and risk-aware use 80, 88 and 64 J for eight accepted results. The shift policy spends 40 J on four retries. The corresponding costs are 10, 11 and 8 J per accepted result. Inverting the signal raises risk-aware consumption to 104 J, or 13 J per result. When job zero fails in both windows, the three totals are 86, 88 and 70 J divided by seven accepted results. All failed attempts count. A deployment would need metered energy, actual quality outcomes, deadlines and a risk signal evaluated on unseen jobs.

## 15 · When can a negative result be reused?

Each replay starts with the same 200 mV record for a hypothesis that requires at least 500 mV. A repeat yields 200 mV. Five other cases yield 800 mV. Four report one change each in the meter, board, range or calibration. The fifth conceals a meter replacement. The three policies repeat every measurement, reuse by hypothesis alone, or require a match on all four context fields.

Across the five accurately reported cases, context matching avoids one measurement and preserves all four discoveries. Hypothesis-only reuse misses all four. With the hidden replacement, even the context match misses a discovery. Each replay is independent and the new reading is used for scoring when a policy skips measurement. Real reuse needs trustworthy equipment identity, recorded measurement limits and a check for unreported changes.

## 16 · Do switching cycles affect availability?

Eight equal slots contain requests for 3, 3, 1, 1, 3, 3, 1 and 1 switching cycles. Each group of four belongs to one mission. Arrival order accepts every available request. The mission cap limits each mission to four cycles. Preventive service uses the next slot whenever the pending request would cross the wear limit. A request crossing that limit without prevention fails and triggers service in the following slot. Service resets wear. Deferred requests leave the observation window. A cycle costs one unit and service costs five. Failed cycles count. Unavailable slots count service time.

At a six-cycle limit, arrival order completes four requests at 6 units per result. The mission cap completes three at 13/3 units and still permits a failure. Preventive service completes six at 22/6 units with two service slots and zero failures. At a 30-cycle limit, arrival order and prevention both complete eight requests for 2 units each with no service. The cap still defers four. The assumed wear threshold drives the difference. A real evaluation needs cycle logs, maintenance history, failure rates and the cost of delayed work.
