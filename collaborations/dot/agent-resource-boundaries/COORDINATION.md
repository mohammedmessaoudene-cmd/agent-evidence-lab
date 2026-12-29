# Coordination, oversight and portability

SPDX-License-Identifier: MIT

Run from the directory containing `coordination.py` with Python 3.11.

```sh
python -I -B -S -X utf8 coordination.py
```

The script writes one JSON object to standard output. Each key is an F01 forecast number. The examples use fixed synthetic inputs and integer counts. A failed check raises an exception even under `-O`. No external services or user records are involved.

The review dates are 30 June 2027 for 02–05 and 31 December 2028 for 13, 14 and 17. The experiments test decision rules. Evidence about actual products, adoption and human outcomes requires separate observation.

For binary comparisons, `missed` counts required actions omitted and `extra` counts actions taken outside the stated rule. Each comparator receives the same visible inputs. The reference rule defines the expected decision for this exercise. Hidden changes and missing values are separate probes outside the main case counts.

## 02 · Conflicting commitments

Two pending requests share a person and a budget of 10. The first occupies slots 8 and 9 and costs 5. The second lasts two slots, starts at 9, 10 or 11 and costs 2, 3 or 4. Previous expenditure is 0 or 2. A shared slot or a total above 10 requires a flag.

Eight of 18 pairs conflict. The confirmed calendar is empty and misses all eight. Checking both pending intervals misses two budget conflicts. Adding the costs catches all eight. At start 10 and previous expenditure 2, changing the price from 3 to 4 crosses the cap.

An unknown balance triggers review even when zero expenditure would leave room. A reported zero concealing expenditure of 3 misses a conflict. Ordinary interval and budget checks suffice on the complete inputs.

## 03 · Withdrawing resolved questions

One answered question has shared ID A, revision 2, choice red and local ID left. Cross two shared IDs, three revisions, two choices and two local IDs. Withdraw a matching copy across queues. Preserve a difference in revision or choice under the same shared ID as a conflict.

Of 24 candidates, two are copies, ten are conflicts and twelve concern another question. The local ID alone misses one copy and withdraws eleven other questions. The shared ID alone withdraws all ten conflicts. A compound key covering shared ID, revision and choice gives the required withdrawals. A missing shared ID leaves one possible duplicate pending for review.

## 04 · Reviewing a changed tool

Hold the version and integer schema constant. Switch the display label, unit and destination independently. The exercise treats the label as cosmetic. A change from grams to kilograms or from destination A to B triggers review.

Six of eight cases require review. The version and schema check misses six. Comparing the entire contract adds one review for a label change alone. Comparing the two relevant fields matches all eight. A null unit or destination triggers review. Both keys must be present in the input. An undisclosed destination change passes the visible check. A contract that exposes and checks both fields suffices under these assumptions.

## 05 · Shared evidence

Three named reviewers agree. Assign each to one of three declared measurement origins in all 27 ordered combinations. The exercise requires three distinct origins and unanimous support to pass a screening step.

Unanimity alone passes all 27, including three cases where every reviewer uses one measurement. Joining the reviews to their origin IDs passes six and withholds 21. A missing ID or a dissenting vote also blocks the step. Three aliases for one measurement can still pass. Distinct IDs give no guarantee of independent judgment or accurate measurements.

## 13 · A queue for human decisions

Fifty routine questions arrive before fifty urgent questions. The deadlines are gesture 100 and gesture 10 respectively. The simulation gives the participant ten gestures and scripts an explicit selection of the first option at each gesture. A group selection covers every listed member. Unanswered requests remain unanswered. A gesture counts a selection and excludes reading and navigation time.

| Policy | Gestures | Answered | Urgent missed | Choices masked |
| --- | ---: | ---: | ---: | ---: |
| Arrival order | 10 | 10 | 50 | 0 |
| Earliest deadline first | 10 | 10 | 40 | 0 |
| Earliest deadline with matching groups | 10 | 50 | 0 | 0 |
| Group by first option after two changes | 10 | 50 | 0 | 2 |
| Match all fields after two changes | 10 | 40 | 10 | 0 |

The initial urgent requests form ten groups of five. Matching requires the same deadline, ordered alternatives and consequence of silence. One altered alternative and one altered consequence split the first group into three. The coarse rule hides both differences. Keeping them visible costs ten timely responses because two groups of five go unserved. Separately, answering the same fifty identical routine questions takes fifty individual gestures or one group selection.

Reject the coarse rule. The grouped result assumes that each selection can apply to all members. The test omits differences in the underlying missions and any cost of inspecting each member. It grants no permission to batch real decisions.

## 14 · Suspending an intention

Suspend a root with a child and grandchild. Another root owns independent work. Both roots also own a shared task. Direct cancellation misses two descendants. Following ownership links stops three tasks, leaves independent work running and records the shared task for review.

The affected inventory contains one ended effect, two active effects and one unknown effect. The unknown prevents a complete accounting. Removing the grandchild link leaves one derived task running. This example supports ordinary dependency traversal when ownership is explicit. Suspension alone leaves effects to be checked separately.

## 17 · Restoring a personal application

A local list displays items by ascending rank, breaking ties by name. Three usage examples cover the highest priority item, a tie and a two-item display. All three input snapshots and expected outputs survive a JSON round trip.

A replacement engine keeps insertion order for tied ranks. It matches two of three examples. Replaying the saved scenarios catches the difference when B precedes A at equal rank. Running the saved implementation with the restored data matches all three. A second replacement that caps the list at two passes every saved example and fails a new three-item case.

A complete backup suffices when the original code remains runnable. Scenarios expose a specific change during migration. The exercise uses two local implementations and leaves cross-provider recovery for a separate trial.
