# Read Overlap Lab 1.0.0

An assistant reads a value from service A. A colleague reads a value from B. Can they report that the two values **held at the same time**? Can they safely say the pair is still current when the answer is delivered?

This offline Python kit separates those questions. It runs two local services in different processes, each with a private SQLite database, and a controller that schedules reads and writes. It also provides a small checker for a three-read observation. The agents in this experiment are deterministic readers. No model, account, remote endpoint or external package is needed.

[Français](LIRE.md) · [Method and assumptions](METHOD.md) · [Recorded grid](expected.json) · [Replacement experiment](retry-results.json) · [License](LICENSE)

## A case that fools a value check

The observed values are A = 0, B = 1, A = 0. These observations fit both histories below. Each pair shows (A, B). Read A in the first state, B at the starred state, and A again at the end.

| History | States | Did (0, 1) ever hold? |
| --- | --- | --- |
| B changes once | (0, 0) → (0, 1)★ | Yes |
| A changes and returns | (0, 0) → (1, 0) → (1, 1)★ → (1, 0) → (0, 0) | No |

If A exposes a revision that advances on every change and cannot roll back, the two histories give different revision evidence. When a shared transactional read is available, use it first.

## Reproduce

Use CPython 3.11 or later with SQLite and a writable temporary directory. Extract the entire archive and run from inside the kit. In PowerShell:

```powershell
Get-Content examples.jsonl | python -I -B -S -X utf8 overlap.py
python -I -B -S -X utf8 check.py
```

On a POSIX shell use `python3 -I -B -S -X utf8 overlap.py < examples.jsonl` and `python3 -I -B -S -X utf8 check.py`. The second command checks all seven [examples](examples.jsonl), the [expected replies](answers.jsonl) and both experiments, then prints the verified JSON. A mismatch produces a nonzero exit. Run `lab.py` or `retry.py` with the same flags for an individual experiment. Their elapsed times go to standard error. The harness launches `service.py` inside fresh temporary directories. Do not run that helper directly.

## Read a result

Send one UTF-8 JSON array per line containing exactly three observations in A, B, A order. See the [input contract](METHOD.md). A successful output can look like this:

```json
{"state":"coexisted","at":"middle_read","pair":["0","1"]}
```

- **coexisted** is conditional on the declared service guarantees. Both values held at the instant of the middle read.
- **unknown** means the evidence does not support that claim. A changed revision does not imply that the pair was impossible.
- **invalid** means the input did not meet the format.

The checker neither proves the service declarations nor protects a subsequent action. If the consumer needs the original pair, a replacement pair is not a confirmation. If the consumer needs the state at action time, use an appropriate transactional or conditional operation at the authority that applies the action.

## What the run established

Of 769 constructed schedules, revision-aware A-B-A confirmed 303 pairs at the middle read and declined 466. None of the 303 was wrong at that read. By delivery, 206 of those pairs differed from the current state. A fourth read, used only after an inconclusive first attempt, allowed 204 additional reports at a **later** observation. In 132 cases the replacement differed from the original pair. These are counts on a designed grid, not estimates of failure rates, time savings or adoption.

Mohammed Messaoudene directed the research. AI assistants contributed to design, implementation, documentation and review. No independent human peer review is claimed. [Citation](CITATION.cff).
