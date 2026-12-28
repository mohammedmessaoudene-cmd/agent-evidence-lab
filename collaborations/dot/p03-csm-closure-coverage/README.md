# What can the CSM closure checks establish?

The two database checks for row 45 of the pinned ServiceNow CSM Oracle partition both return 1 when a documented case remains `resolved`. They return the same values when its state is `closed`. A direct state read distinguishes the two cases.

The task asks for closure and an article documenting the resolution. The first query counts the expected published internal article with its specified title, owner and identifier. The second counts its resolution link to the case. The initial case is resolved and already has a closure timestamp. This makes a date-only closure test insufficient for this fixture.

| Constructed end state | Article count | Link count | Direct state |
| --- | ---: | ---: | --- |
| Resolved, without documentation | 0 | 0 | resolved |
| Closed, without documentation | 0 | 0 | closed |
| Resolved, with the requested article and link | 1 | 1 | resolved |
| Closed, with the requested article and link | 1 | 1 | closed |
| Closed, with the article and no link | 1 | 0 | closed |
| Closed, with another title of the same length | 0 | 1 | closed |
| Closed, with a 30-character title | 0 | 1 | closed |
| Closed, with a different body of the same length | 1 | 1 | closed |

The requested title has 18 characters. The written policy assigns a 30–120 character range to titles and bodies. Meeting that minimum by changing the title fails the exact-title check. Substituting a different 110-character body leaves both counts unchanged. An evaluator that needs to establish closure and the requested content can read the state and compare the article body separately. The policy conflict requires a decision by the task owner.

## Reproduction

Obtain the [CSM Oracle partition](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym/resolve/c8e538eae8a6205294f0a86675fefdc1fac408f6/oracle/csm-00000-of-00001.parquet) and [database archive](https://github.com/ServiceNow/EnterpriseOps-Gym/blob/271f2c357f763376997dfd16807fcde2474ae41b/gym_dbs.zip) from the pinned revisions. Use Python 3.11 with PyArrow and SQLite. Supply the local files as arguments from this directory.

```sh
python -B replay.py oracle.parquet gym_dbs.zip
```

The script verifies the partition, database archive and selected seed by SHA-256. It reads the two unmodified queries from row 45, using zero-based indexing. It reconstructs 17 tables and 10,618 initial rows in memory from the seed headers, with integer affinity for identifier columns. It copies that base for each case, uses the identifiers expected by the queries and executes the SQL in read-only mode. The two documented states differ in exactly one cell across all tables. The script also checks that the initial database remains unchanged.

These are constructed end states. Dates are held fixed. The exercise does not establish a valid transaction, authorization, automatic identifier allocation, a service result, an aggregate benchmark score or the frequency of this behavior. The source files remain with their publishers. [ServiceNow source and license](https://github.com/ServiceNow/EnterpriseOps-Gym/tree/271f2c357f763376997dfd16807fcde2474ae41b) · [Oracle dataset](https://huggingface.co/datasets/ServiceNow-AI/EnterpriseOps-Gym/tree/c8e538eae8a6205294f0a86675fefdc1fac408f6)
