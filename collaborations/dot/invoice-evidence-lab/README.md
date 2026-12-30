# Invoice Evidence Lab

**Version 1.0.0 · Mohammed Messaoudene · Research software · MIT**

[Guide en français](LIRE.md) · [Offline simulator in French](simulator.html) · [Method and results](METHOD.md)

An assistant sees ten units delivered, nine accepted and a bill for ten euros. Can it report that the match fails? In this experiment, yes. Can it say why? The first failed check depends on what was billed.

This package separates a decision from its explanation. It computes every answer compatible with a finite set of possible contracts. When the answers differ, the reader returns `unknown` with two conflicting alternatives. The software also counts the additional reads needed to settle each question under explicit access assumptions.

## Try it

Extract the distribution. Run the following commands in its directory with Python 3.11. No network, packages, credentials or write access are needed. Open `simulator.html` locally to compare the three contracts.

```sh
python -I -B -S -X utf8 audit.py
python -I -B -S -X utf8 audit.py 6 3 10 match
python -I -B -S -X utf8 audit.py 6 3 10 reason
python -I -B -S -X utf8 audit.py 6 3 9 match immediate,full
python -I -B -S -X utf8 audit.py --csv
```

The first command recomputes [the reference results](expected.json) and checks them, including 4,900 nonempty subsets with their respective goals and summaries. The next commands inspect a summary. The last prints the 1,050 profiles as CSV on standard output.

| Argument | Accepted values |
|---|---|
| Accepted in lot A | Integer from 0 to 6 |
| Accepted in lot B | Integer from 0 to 4 |
| Invoice amount | Integer from 1 to 10 euros, at 1 euro per unit |
| Goal | `match` for a binary result or `reason` for the first failed check or success |
| Optional evidence | A comma-separated subset of `line,immediate,full` without spaces. Omitting it leaves all three possible. |

The subset is a trusted input. A caller must justify any exclusion. Unsupported kinds and empty or duplicate options are rejected. The suggested first binary test, when present, assumes two independently available predicates. It says which field to read, without claiming the field was read.

## Results at a glance

Of 350 summaries, 176 determine the binary answer even when all three contracts remain possible. Only one determines the exact result. The distinction matters even with perfect arithmetic.

When each read costs one unit, a direct conditional lookup ties the best binary strategy on the binary task and wins on the explanation task. More elaborate questioning helps only under specific access and cost assumptions. [See the counterexamples and the price comparison](METHOD.md).

## Scope and attribution

The model is a restricted interpretation of a [public working draft on invoice reconciliation](https://github.com/KomalSrinivasan/ucp/blob/db5244801ecee17e4c80a72637a1c27dd000b7d2/docs/specification/shopping/extensions/b2b-reconciliation.md#L132-L248). A [public question](https://github.com/Universal-Commerce-Protocol/ucp/issues/1153#issuecomment-8210733145) motivated the constructed split. This is original research software using synthetic records. There is no connection to a payment system. A successful match never authorizes a payment or releases a hold. No field adoption, measured business savings, compliance certification or UCP endorsement is claimed.

Mohammed Messaoudene directed the research. AI assistants contributed to design, implementation, analysis, writing and verification. The reviews were AI-assisted, with no claim of independent human peer review. The [MIT license](LICENSE) covers the original contents of this package. External documents remain under their own terms. [Citation metadata](CITATION.cff).
