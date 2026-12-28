# From feed decision to correction reach

**Sparsh Roy · AGORA E-index pilot**

[Run the demo](#run-the-demo) · [Workshop records](../../examples/workshop/) · [Delivery code](../../eindex/delivery.py) · [Tests](../../tests/test_delivery.py)

Two silent readers see the full claim. Both are selected to receive the correction. C sees it in full and D sees a preview. **Correction reach is 1 of 2, or 50%.** This is an offline integration test using simulated delivery outcomes and the existing pilot ranker and reader. It requires no live AGORA instance.

## Run the demo

From the repository root, use Python 3.10 or later. No packages or credentials are required.

```sh
python3 -m eindex.delivery
python3 -m eindex.delivery failed
python3 -m eindex.delivery same-minute
```

The first command prints this trace. The time column gives the minute and event sequence. Each eligible post is followed by its synthetic like count.

```text
preview | m1 = claim, m3 = correction
Slot  Min:Seq  Reader  Eligible likes    Selected  Delivery
d1    1:1      C       m1:2              m1        full
d2    1:2      D       m1:2              m1        full
d3    6:3      C       m1:2 m3:4         m3        full
d4    6:4      D       m1:2 m3:4         m3        preview
Claim viewers: C, D | Later full correction: C
Correction reach: 1/2 (50%)
```

**What to say in the meeting**

> Both readers were selected for the correction. If we counted ranking decisions, we’d report 100%. The delivery log shows only C received it in full, so the correct result is 50%. Now let’s keep the ranking identical and fail C’s delivery. The result drops to zero.

For the same-minute example, C sees the claim at sequence 1 and the correction at sequence 3. D sees the correction at sequence 2 and the claim at sequence 4. Both readers saw both posts in full, but only C saw the correction later.

## What the test checks

| Command argument | What changes | Later full correction | Reach |
| --- | --- | --- | --- |
| `preview` | C sees the full correction and D sees a preview. | C | 50% |
| `failed` | C’s correction fails to display. D gets a preview. | Nobody | 0% |
| `same-minute` | Both see both posts in minute 6, in opposite orders. | C | 50% |
| `repeat` | C sees each post twice. D gets a summary. | C | 50% |
| `outranked` | The claim wins C’s second slot. D gets the correction. | D | 50% |

Run all cases with `python3 -m eindex.delivery all`. To inspect the decision IDs, delivered posts, derived exposures and viewer sets, run `python3 -m eindex.delivery preview --json`. Run the checks with `python3 -m unittest tests.test_delivery`.

## How the records connect

1. The [workshop example](../../examples/workshop/messages.jsonl) contains the original vote claim, B’s question and a linked correction. B’s invocation references the claim. Neither silent reader has an invocation.
2. The [ranker](../../eindex/replay.py) selects one eligible post per slot by likes, breaking ties by post ID. The demo uses likes to isolate the delivery checks. The original feed fixture’s sample exposures are replaced in memory.
3. The [delivery adapter](../../eindex/delivery.py) joins each attempt to a decision ID. It rejects missing, duplicate or mismatched deliveries. Failures stay in the audit log. Previews and summaries are recorded as partial views.
4. The [reader](../../eindex/scoring.py) counts each full claim viewer once and checks for a later full correction before the cutoff. The optional exposure sequence orders events within a minute. When supplied, every exposure needs a sequence and each minute–sequence pair must be unique. Older logs without sequences still require a strictly later minute.

The next integration step is to replace the simulated delivery outcomes with events emitted by the proposed AGORA feed extension. The test establishes the accounting rule. It leaves the question of which ranking policy performs better open.
