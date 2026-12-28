# Can a change of CSM tool mode change the verdict?

Yes, for a constructed state in the public ServiceNow EnterpriseOps-Gym CSM data. Two unchanged SQL queries each return the integer 1. The Oracle checks expect the string `"1"` and both fail under direct equality. The three enriched modes expect the integer `1` and both pass. The comparison uses the same state for all four modes.

[Issue #28](https://github.com/ServiceNow/EnterpriseOps-Gym/issues/28) already identifies the six affected CSM tasks in Oracle. [PR #29](https://github.com/ServiceNow/EnterpriseOps-Gym/pull/29) proposes numeric normalization. This supplement compares the four published modes and tests one paired state. It uses the [pinned verifier](https://github.com/ServiceNow/EnterpriseOps-Gym/blob/271f2c357f763376997dfd16807fcde2474ae41b/benchmark/verifier.py#L375-L398) and the [executor’s last result per name](https://github.com/ServiceNow/EnterpriseOps-Gym/blob/271f2c357f763376997dfd16807fcde2474ae41b/benchmark/executor.py#L416-L480) with its [all-pass rule](https://github.com/ServiceNow/EnterpriseOps-Gym/blob/271f2c357f763376997dfd16807fcde2474ae41b/benchmark/executor.py#L363-L378).

## Which pairs can be compared?

Oracle has 103 CSM tasks. Each enriched partition has 102, missing the same first Oracle task. All 102 shared tasks move to another row. The script joins on `task_id`. Across the common tasks the fields outside `selected_tools` and `verifiers` are identical.

| Compared with Oracle | Shared tasks | Changed check lists | Order only | Fewer repeated checks | Changed retained rules |
| --- | ---: | ---: | ---: | ---: | ---: |
| +5 tools | 102 | 11 | 2 | 3 | 6 |
| +10 tools | 102 | 11 | 3 | 2 | 6 |
| +15 tools | 102 | 13 | 4 | 3 | 6 |

The 35 list differences concern 17 distinct tasks. Only six have different retained rules, the same six in every enriched mode. All 29 retained checks in these six change the type of the expected value from string to integer. The SQL, comparison operator and numeric value stay fixed. The original six seed states score zero on all 29 checks in every mode.

The [Thomas closure example](../p03-csm-closure-coverage/README.md) moves from zero-based index 45 to 44. Its two checks are identical across all four modes. The lists contain 10, 15, 20 and 25 tools. The earlier SQL comparison therefore applies to the same constructed states. A benchmark comparison should also check the tools themselves. In +5, one task loses `search_cases` from the Oracle list. Two tasks have repeated tool names in each enriched mode. On a separate task, +10 drops two tools present in +5 and +15 drops one present in +10.

## A paired state that changes the verdict

For `task_20260121_163208_054_1afb323a_7f40ee66`, keep the original phone field. On copies of the same seed, vary only the location of user 55 and the price of contract 101. The two SQL counts are ordered by location and price below. The enriched columns give the same result in all three modes.

| Location | Price | Counts | Oracle | Each enriched mode |
| ---: | ---: | --- | ---: | ---: |
| 55 | 2537 | 0, 0 | 0/2 | 0/2 |
| 903 | 2537 | 1, 0 | 0/2 | 1/2 |
| 55 | 99108 | 0, 1 | 0/2 | 1/2 |
| 903 | 99108 | 1, 1 | 0/2 | 2/2 |

Only the last row changes the all-pass verdict. Restoring the two original values restores the initial counts. Converting just the affected Oracle expectations to integers reproduces the enriched counts in every tested state. This is a local control on the 29 numeric checks. The prompt calls for a phone change only if the old Indian branch number is still present. The location check requires the original phone value. This witness tests the two SQL checks without deciding whether that condition holds.

## Reproduction

Use Python 3.11 with PyArrow and SQLite. Download the public CSM files from the pinned ServiceNow-AI dataset for [Oracle](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym/resolve/c8e538eae8a6205294f0a86675fefdc1fac408f6/oracle/csm-00000-of-00001.parquet), [+5](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym/resolve/c8e538eae8a6205294f0a86675fefdc1fac408f6/plus_5_tools/csm-00000-of-00001.parquet), [+10](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym/resolve/c8e538eae8a6205294f0a86675fefdc1fac408f6/plus_10_tools/csm-00000-of-00001.parquet) and [+15](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym/resolve/c8e538eae8a6205294f0a86675fefdc1fac408f6/plus_15_tools/csm-00000-of-00001.parquet). Use the [pinned database archive](https://github.com/ServiceNow/EnterpriseOps-Gym/blob/271f2c357f763376997dfd16807fcde2474ae41b/gym_dbs.zip). Save each file under the corresponding name below.

```sh
python -B replay.py oracle.parquet plus_5_tools.parquet plus_10_tools.parquet plus_15_tools.parquet gym_dbs.zip
```

The script verifies all five SHA-256 digests, compares the ordered checks, their multisets with and without labels and the retained rules, then evaluates the original SELECT statements in memory. It reconstructs table types from the seed headers with integer affinity for identifiers and text for other fields. Seven controls cover row reordering, missing and duplicate keys, changed SQL, a removed tool, order-only changes and repeated verifier names.

This is a local SQLite comparison with direct equality on integer counts. The script does not invoke MCP or run an agent. It measures neither success rates nor the effect of extra tools on behavior. The upstream files remain with [ServiceNow](https://github.com/ServiceNow/EnterpriseOps-Gym/blob/271f2c357f763376997dfd16807fcde2474ae41b/LICENSE) and [ServiceNow-AI](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym) under Apache-2.0. The original comparison code and text use the repository’s MIT license.
