# When can a second reader preserve a caption?

## Questions and decision rule

A source percentage is an integer number of thousandths from 0 to 100,000 inclusive. Rounding to a hundredth produces the table. The desired caption is the source rounded directly to a tenth. For each reading, consider every source compatible with the stated tie rule, the table entry, the equality flag if known and the original if supplied.

For each field separately, return a definite answer exactly when its set of possible answers has one member. Zero compatible sources makes the record invalid. If two permitted sources imply different answers, any single answer based solely on that record must be wrong for at least one source. This is why an abstention can be necessary. With the original in hand, use direct rounding.

## Reproduction on the whole grid

[check.py](check.py) enumerates every source, forms its table entry by decimal quantization, and groups the direct answers by what the reader sees. It uses no result from either reader to construct the groups. [relay.py](relay.py) tries the possible thousandths within half a hundredth of each reading and keeps the ones that round back. [relay.mjs](relay.mjs) uses integer endpoints and parity. Both readers admit at most eleven candidates per record.

For each tie rule there are 100,001 original values, 20,002 table and basis pairs with the original hidden, and 10,001 table entries with both the basis and the original hidden. These yield 130,004 records per reader and rule. Checks also include 13 examples and 18 invalid rows once per reader. Comparisons use parsed fields. Object key order and whitespace are immaterial.

| Result across the 100,001 sources | Half up | Half even |
| --- | ---: | ---: |
| Re-rounding the table changes the direct caption | 5,000 | 4,000 |
| Re-rounding alone promotes a caption below 100.0 to 100.0 | 5 | 4 |
| Sources with undecidable caption, basis known | 9,000 | 8,000 |
| Sources with undecidable caption, basis unknown | 10,000 | 9,000 |
| Sources with undecidable warning, basis known | 9 | 8 |
| Sources with undecidable warning, basis unknown | 16 | 15 |

A count of source values is different from a count of distinct observations. For example, with ties up, the nine uncertain warning sources with known basis all give the single observation 99.95 marked rounded. If a caption is required, ask for more data in 9,000 source cases under this rule. If only the warning is needed, nine cases suffice. These are counts on a synthetic grid. Their relative frequencies in a live workflow are unknown.

## A manual check for another implementation

Try the exact input 12.250. The table reads 12.25 under either rule. Direct rounding yields 12.3 for half up and 12.2 for half even. A warning is unnecessary in either case. Now remove the original and change the basis to rounded. The caption is undecidable while the warning remains false.

## Scope

This package illustrates a classical double-rounding effect. It supplies a small interoperability test for caption generators, with no claim to a new rounding algorithm or a new standard. It excludes negative values, input beyond three decimal places, locale conversion, binary measurement uncertainty and different tie rules between stages. An exact value of 100 in the source does not establish that a survey included everyone.

[Python decimal rounding modes](https://docs.python.org/3/library/decimal.html#rounding-modes) specify the decimal operations. [Google Sheets value render options](https://developers.google.com/workspace/sheets/api/reference/rest/v4/ValueRenderOption) illustrate a way to request values before display formatting. [Microsoft's precision guidance](https://support.microsoft.com/en-gb/excel/set-rounding-precision) describes risks of calculations using displayed precision. The [public discussion of rounded percentages](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8248806779) motivated the warning question. The software here uses generated numbers only. It does not exercise these providers or infer their implementation rules.
