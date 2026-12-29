# Agent Resource Boundaries: 18 Reproducible Experiments on Shared Capacity, Human Oversight and Test Benches

**Version 1.0.0 · Mohammed Messaoudene · MIT**  
[Français](LIRE.md) · [Experiments and decision criteria](ROADMAP.md) · [Reference results](expected.json)

An assistant can spend nothing and still deprive another person of a slot. Two reviewers can agree because they relied on the same observation. A diagnostic instrument can make an adaptive policy look excellent until its time budget changes. This software lets readers reproduce and challenge those three kinds of decision.

## Reproduce the complete result

Download and extract the kit. Use a standard Python 3.11 installation with SQLite, threads and a writable temporary directory. From this directory run:

```sh
python -I -B -S -X utf8 run.py
```

Expected output: `18/18 synthetic experiments match the reference output.` The command executes the three modules locally and compares every returned field with the frozen JSON. Run with `--json` to print the fresh measurements without the comparison. No account, remote service, third-party Python package, physical instrument or language model is required. The contention test creates a temporary local database. Data, costs and thresholds are synthetic.

| Question | Implementation and methods | Selected result |
| --- | --- | --- |
| What does a comparison withhold? | [capacity.py](capacity.py) · [Methods](CAPACITY.md) | At most one unit is allowed. Opening six offers exceeds this ceiling in 57 of 64 binary worlds. A correct bound eliminates the modeled overruns. In 64 of 729 uncertain worlds, the bound allows only one offer. |
| Can several questions be handled together? | [coordination.py](coordination.py) · [Methods](COORDINATION.md) | Grouping by the first choice hides two changes. Preserving them means ten urgent questions miss their deadline in this scripted queue. |
| Which instrument reading should run next? | [bench.py](bench.py) · [Methods](BENCH.md) | With four seconds per case, the adaptive and fixed plans identify 8 and 4 of 8 faults. With three seconds they identify 0 and 2 respectively. |

Open [simulator.html](simulator.html) in a local browser to explore six suppliers in French. The display uses no network. The [roadmap](ROADMAP.md) connects all 18 experiments to separate, future observations. The source files contain the inputs and negative controls. The JSON is a regression target generated with this implementation. Reproducing it does not independently validate the model.

## Scope and reuse

These are bounded counterexamples and baseline comparisons. The studies do not measure adoption, commercial returns, prevalence, workplace productivity or performance on a real instrument. No protocol certification, institutional endorsement or human peer review is claimed. Ordinary counting, a relational join or atomic allocation is sufficient in several cases.

Mohammed Messaoudene set the research direction. AI assistants contributed to the experimental design, implementation, writing and adversarial checks. The original code and documentation are released under the [MIT license](LICENSE). Referenced specifications and external projects retain their respective rights. No external dataset, upstream implementation or archived third-party specification is bundled.

Use [CITATION.cff](CITATION.cff) for attribution. Cite the version used and the experiment numbers when reporting results.
