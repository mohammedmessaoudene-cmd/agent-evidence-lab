# Does the cached value change the voltage decision?

A cached value can disagree with a reference reading even when the caller had no fresh value available. This example tests a narrower question. Would the same declared threshold rule have produced a different decision if the caller had used the unique, earlier publication associated with that request?

The [P05 observer](../../../projects/P05_test_dossier/acquisition_gate/README.md) first verifies the manifest, event links, clock identity and witness coverage. The additional comparison uses only the synthetic rule `example-low-v1`. It returns LOW below 100 µV and NORMAL at or above 100 µV.

For request Q2, a cached conversion A1 supplies 80 µV. The recorded call is LOW. The independent reference interval in the fixture is 118–122 µV. When a second conversion A2 at 121 µV is published at 50 ns, it precedes both the response at 51 ns and the earliest possible decision time. The same rule returns NORMAL for A2. This agrees with the reference.

| Variation on Q2 | Result |
| --- | --- |
| A2 published at 50 ns with 121 µV | Change agrees with reference |
| A2 published at 50 ns with 80 µV | Decision unchanged |
| A2 published at 50 ns with 100 µV | Change agrees with reference |
| No A2 or multiple attributed conversions | Unknown |
| Publication absent, simultaneous with response or late | Unknown |
| Reference straddles the threshold | Unknown |
| Inconsistent call or unrecognized rule | Unknown |
| A2 would disagree with the reference | Change disagrees with reference |
| A2 precedes the request that triggered it | Rejected by the observer |

## Reproduction

Run from the repository root with Python 3.11 or later. The script uses the standard library and the existing P05 collector and observer.

```sh
python -I -B -S collaborations/dot/p05-cache-decision/replay.py
```

The replay verifies the source files and fixture, builds 13 temporary variants and checks the expected result for each. A separate SQLite expression checks the threshold decisions. A fresh publication must be strictly earlier than the response and the earliest possible decision. Equality leaves ordering uncertain under this conservative rule.

The calculation assumes that the synthetic rule and timestamps describe the events faithfully. Publication time alone cannot prove that the caller could read the value. The comparison measures a conditional change in the decision. A causal effect in the field would require a separate observation. Physical tests remain `NOT_RUN`.
