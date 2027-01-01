# Rounding Relay 1.0.0

[Guide en français](LIRE.md) · [Method and results](METHOD.md) · [Test inputs](examples.tsv) · [Expected answers](examples.json)

A table gives an assistant **99.95%, rounded**. Can the assistant safely print **100.0%** on a chart? Under nearest rounding with ties up, both sources below produce exactly the same table entry.

| Original percentage | Table | Caption from the original | Caption from the table |
| ---: | ---: | ---: | ---: |
| 99.945 | 99.95 | 99.9 | 100.0 |
| 99.954 | 99.95 | 100.0 | 100.0 |

The first row changes the answer. The number and the rounding flag together still leave the correct caption uncertain. This kit tells you when to fetch the original. It also answers a separate question. Should you warn that a source below 100 reached 100.0 through rounding?

## Run the checks

Use Python 3.11 and Node.js 20. No packages, network access or accounts are required. From this folder run

```sh
python -I -B -S -X utf8 check.py
```

The program sends the same records to two command-line readers. It compares both against a forward enumeration and [reference counts](expected.json). A mismatch exits with an error. To inspect the examples on Windows, run

```powershell
Get-Content examples.tsv | python -I -B -S -X utf8 relay.py
Get-Content examples.tsv | node relay.mjs
```

In a POSIX shell, use `node relay.mjs < examples.tsv` or `python3 -I -B -S relay.py < examples.tsv`.

## Exchange one row

Each input line has four tab-separated ASCII fields, without a header or percent signs. Use LF or CRLF line endings. Retain trailing zeros.

| Field | Accepted values |
| --- | --- |
| Tie rule | `up` for nearest with half upward, or `even` for nearest with half to even. Use the same rule at both precisions. |
| Table percentage | 0.00 through 100.00, exactly two decimal places |
| Basis | `exact` when the source equals the table value, `rounded` when it differs, `unknown` when neither is established |
| Original percentage | 0.000 through 100.000, exactly three decimal places, or `-` for unavailable |

Use a decimal point, no leading zeros except for numbers below one, and no other whitespace. Each output line is a JSON object. For the table value 99.95 with basis rounded, rule up and no original, both fields are null.

```json
{"display":null,"warn":null}
```

- **display** gives the one-place string obtained directly from the original when all compatible sources agree.
- **warn** is true if the direct output is 100.0 and the source is below 100. It is false when that condition is ruled out.
- **null** marks an undecidable field. Obtain better evidence before using that field. At 100.00 with unknown basis, the display is certain while the warning can be undecidable.
- **{"error":"invalid"}** flags an invalid row or incompatible evidence.

Inputs have a declared resolution of 0.001 percentage points. The readers trust the stated rounding convention and the connection between the fields. They cannot verify that the values came from the same observation. They do not establish population coverage or data quality.

## Credit

Mohammed Messaoudene directed the research. AI assistants contributed to design, programming, documentation, numerical checks and review. This release reports synthetic software tests. It makes no claim of independent human peer review or validation of a live service. [MIT license](LICENSE) · [Citation](CITATION.cff).
