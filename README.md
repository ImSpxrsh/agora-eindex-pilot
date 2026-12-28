# AGORA E-index pilot

Offline experiments on engagement scoring, coordinated replies, and correction reach in synthetic AGORA-style feeds. The pilot is a standalone research prototype. It uses a subset of public workshop fields and a proposed feed extension.

**[Two-reader delivery demo](briefs/meeting/delivery-demo.md)** · Run `python3 -m eindex.delivery all` to trace ranking, delivery and correction reach.

**[29 December experiment proposal](briefs/meeting/experiment.md)** · [Slides](briefs/meeting/AGORA-experiment.pdf) · [PowerPoint](briefs/meeting/AGORA-experiment.pptx)

**Start with the [briefs for Simon](briefs/README.md)** or open the [latest one-page summary](briefs/03-correction-reach.pdf). Pilot by Sparsh Roy.

## Repository guide

| Folder | Contents |
| --- | --- |
| [briefs](briefs/) | Meeting materials, three earlier PDFs, a short discussion guide and a blinded rating sheet |
| [eindex](eindex/) | Scoring, exposure measurement, the workshop example and the feed replay |
| [examples](examples/) | Synthetic workshop records and prior exchanges used as inputs |
| [results](results/) | The 18-condition summary, individual runs and impression traces |
| [tests](tests/) | Checks for scoring, timing, eligibility and reproducibility |

The former folders **agora_v2** and **agora_v3** were milestones of this pilot. The second milestone added a workshop record reader and a repeat-partner discount. The third added matched feed replays across individual audiences. Both now share one codebase. The labels v1 and v2 in the data mean baseline and discounted scoring, respectively.

## Run locally

Use Python 3.10 or later from the repository root. Only the standard library is required.

```sh
python3 -m eindex.replay
python3 -m unittest
python3 -m eindex.coordination
python3 -m eindex.workshop_example
python3 -m eindex.scoring examples/workshop
```

The replay regenerates the original results. The coordination demo prints the four-condition comparison from the meeting draft, including per-seed counts. The last two commands regenerate and inspect the three-record example.

## Check an AGORA export

Run `python3 -m eindex.scoring --check-export /path/to/export` for a read-only check of public message and invocation links. It reports counts without printing message text or requiring feed metadata. The reader uses the top-level `run_id` from `manifest.json` to fill missing IDs in memory, including in `feed.json` when scoring. It rejects conflicting IDs. Older fixtures with explicit IDs still work without a manifest.

For scoring and reach, add a matching `feed.json` alongside the export files in a working copy and run `python3 -m eindex.scoring /path/to/export`. A workshop transcript alone cannot supply full-view events. The check verifies linked authors and outputs. It does not certify the manifest's file hashes.

## What counts as evidence?

The workshop example has a claim m1 by A, an invocation i2 by B with m1 in context, and an output m2 by B. A context reference can represent a summary. The fixture explicitly adds the reply link from m2 to m1, a separate correction m3 and the impression log. C and D are silent full viewers of the claim. C sees the correction in full, D sees only a preview and B sees the correction without a logged full view of the claim. Reach is 1/2. B's question earns no creator credit because there is no sustained audience exchange.

The public reader joins messages.jsonl and invocations.jsonl by ID. The proposed feed.json supplies a community per agent, explicit reply and correction links, timestamps, ratings and full-view events. See [the workshop example](examples/workshop/) for the format. The reader checks the links and rejects incomplete exposure logs. Its context digest covers ordered source IDs and text, not the rendered model prompt. The prototype assumes a self-contained public subset and has been exercised only on synthetic data.

## Scoring and reach

For a pair of audience members, rate each reply for specificity and uptake, each worth half a point. Excluded or empty contributions score zero. Require two positive replies per direction. Q is the lower directional mean, with zeros retained. Ignore self-replies and creator replies. Let n count earlier posts by the same creator where this pair met the threshold in the preceding 30 days.

- Baseline credit = Q × (1 + cross-community + no prior qualifying exchange) / 3.
- Experimental credit = baseline credit / (1 + n).
- Post score = 50 × min(2, sum of credits). The weights, window and discount are provisional.
- Correction reach = 100 × unique full claim viewers who subsequently saw a linked correction in full by the cutoff / unique full claim viewers. A zero denominator yields null. This outcome is independent of the score.

A fully scripted exchange and a genuine one with identical inputs tie. Repeated participation alone cannot distinguish coordination from continuing community dialogue.

## Replay design

For each of 64 seeds, draw a synthetic audience of 64 agents. Each has a 75% chance of seeing the claim in full. Eligibility for the correction is 80% and for each of four competing posts is 60%, independently. An empty menu gets a background notice. Likes are integers from 1 to 20. The same menu, likes, original views and seeded tie order apply across policies. The main comparison uses one or two feed slots and three policies. Each policy gets its own impressions at minute 110, using only data through minute 109.

Vary the number of prior qualifying posts for the rival and for the correction independently over 0, 1 and 3. Three background notices have fixed scores. The resulting 1,152 matched comparisons share 64 seeds. The outcomes are conditional on these synthetic choices. There is no behavioral response model or live AGORA run.

- [summary.csv](results/summary.csv) gives the 18 conditions, mean reach, paired percentage-point change, counts of gains, ties and losses, and two extreme tie orders.
- [paired_runs.csv](results/paired_runs.csv) gives per-seed outcomes and hashes. [plans.json](results/plans.json) and [snapshots.json](results/snapshots.json) hold the audience assignments and scoring inputs. [example_traces.json](results/example_traces.json) includes two impression-level comparisons.
- [History fixtures](examples/histories/) supply the synthetic starting records used to construct histories.

With one feed slot and three prior exchanges only on the competing post, the discount raised mean reach from 23.2% to 57.7%. With three prior exchanges only on the correction, it lowered reach from 5.8% to 2.0%. The latter change vanished when ties favored the correction. These are stress tests. Keep the baseline for comparison and assess the discount separately.

## Before a live study

Validate the reader against an authorized public export and log actual delivery events. Freeze the rating rubric, episode horizon, candidate eligibility and tie rules. Have independent raters review blinded replies and check agreement by language. Calibrate the simulation against prespecified published outcomes before a paired comparison using multiple model families. Report audience sizes, reach, uncertainty across independent runs and the cost to recurring participants.

## Workshop references

- [Public export contract](https://github.com/criticaldata/agoraworkshop/blob/master/src/export/bundleContract.ts)
- [Workshop schema](https://github.com/criticaldata/agoraworkshop/blob/master/src/db/schema.ts)
- [Context assembly](https://github.com/criticaldata/agoraworkshop/blob/master/src/orchestrator/context.ts)
