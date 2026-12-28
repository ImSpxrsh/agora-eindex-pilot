# Does the correction reach the original audience?

**AGORA experiment proposal · Sparsh Roy · 29 December 2026**

[Meeting slides](AGORA-experiment.pptx) · [Slide preview](AGORA-experiment.pdf) · [Workshop example](../../examples/workshop/) · [Runnable comparison](../../eindex/coordination.py)

## Decision for the meeting

Can we run a small, controlled feed experiment with a shared claim audience, then repeat it with a coordinated group boosting a competing post? The primary question is whether the original E-index changes the share of claim viewers who later see the full correction. The second question is how much that difference changes under coordination.

Simon reported matching 19 synthetic messages after adding the manifest run ID. His simulated silent-reader check counted one of two viewers. The reader now takes the ID directly from the manifest. We still need delivery events from the feed extension.

## Proposed first run

| Stage | Proposed setup | Check before proceeding |
| --- | --- | --- |
| Freeze the population | 64 synthetic readers in two communities, with the same mix of agent models and a fixed network per seed. Start with one network and record its adjacency list. | Each policy receives identical agent profiles, initial posts, network, model settings and seed. |
| Establish exposure | Show a fictional claim to a predefined audience before ranking starts. Record each full delivery. Keep the original audience fixed for all four arms. | Every arm has the same viewer IDs. Include silent readers and deduplicate repeat views. |
| Apply the intervention | Four accounts contribute the same number of comments and likes on a competing post. In the control they comment independently. In the coordinated arm they alternate replies in two cross-community pairs. | Keep the starting posts, participation budgets, timing and correction unchanged. Record the actual reply links and ratings. |
| Rank the feed | Use one full slot per reader, with a second-slot sensitivity run. Freeze eligibility lists, correction timing and a seeded tie order before scoring. Run likes and baseline E-index separately in each condition. | Use only events available at the ranking cutoff. Save the eligible IDs, scores, chosen post and delivery event for every slot. |
| Measure | Close the window after the final scheduled delivery. Count distinct claim viewers who later saw the linked correction in full. | Check that every credited reader has two ordered full impressions. Report the numerator, denominator and eligible count. |

The first implementation can use fixed responses and a shared candidate list per reader. In the next stage, allow agents to respond and update the feed each round. Reset state between arms and keep random draws aligned by agent and round. Record changes in eligibility as an outcome when behavior affects the feed.

## Scoring and analysis

Use the original E-index. A reply earns half a point for a specific contribution and half for uptake. Require two positive replies in each direction and use the lower directional mean. Apply the original community and novelty weights. The repeat-partner discount stays outside this experiment. A useful scripted answer can still earn full credit.

For each seed, calculate the difference in correction reach between E-index and likes in percentage points. Subtract the difference under independent comments from the difference under coordination. A negative result means coordination reduced the advantage of E-index over likes. Report both differences alongside the interaction. Keep the exposure outcome independent of the score.

Use the seed as the unit of replication. For a full experiment, choose the number of seeds after a cost and variance pilot. Estimate uncertainty by resampling whole four-arm blocks. Report total claim reach, competing-post reach, correction eligibility and the share of original viewers who saw a correction without replying. For a later behavioral study, ask a private follow-up question about the claim to measure belief change separately.

## Worked example for the call

Run `python3 -m eindex.coordination` from the repository root. The demo uses 64 seeded audiences, one slot and five candidate posts. It holds the text, authors, timing and likes fixed and changes the competing post's reply links. The control attaches the comments to the creator's post. The linked condition uses two four-turn exchanges. The competing post scores 0 and 75 respectively, while the correction scores 37.5 in both. This isolates a scoring mechanism with assigned ratings and fixed inputs.

| Structure | Likes reach | Baseline reach | Paired difference |
| --- | ---: | ---: | ---: |
| Direct comments | 22.55% | 57.68% | +35.13 points |
| Linked replies | 22.55% | 23.23% | +0.68 points |

The difference in lift is −34.45 points. The demo deliberately holds likes fixed, so the likes arm is a control. The result depends on these synthetic menus, ratings and ties. A live study should allow independently authored comments and measure whether coordinated accounts gain an advantage under realistic behavior.

## What we need from the feed extension

- **Export** — `manifest.json`, `messages.jsonl` and `invocations.jsonl` from the same run. Run `python3 -m eindex.scoring --check-export /path/to/export` to validate public message links without a feed log.
- **Feed metadata** — community by agent, explicit reply parent, correction target, timing, reply ratings and full-view events. See [the example](../../examples/workshop/feed.json). Save previews and summaries as distinct event types in the source log. Map only full displays to `full: true`.
- **Audit trail** — log the run, arm, reader, slot, candidate IDs, scores, tie order and delivered ID. Keep the decision and the actual display as separate events. Reconcile expected slots with deliveries before marking the exposure log complete.
- **Timing** — use a common clock with sufficient resolution to order displays. The reader can order events in the same minute when each exposure carries a sequence number. Without sequences, the correction must appear in a later minute. See the [delivery demo](delivery-demo.md).

## Questions to settle with Simon and Mateo

1. Can the feed extension emit a delivery record for every full view, including readers who take no action?
2. Can we start with a fixed two-community network and one slot? Who will freeze the eligibility lists and tie order?
3. Should the first coordinated group use a fixed script, or should agents choose their own replies under a shared instruction?
4. Who will review the ratings and agree on criteria for calibration before live comparisons?

**Suggested handoff** — Simon checks exporter and delivery fields, Mateo reviews the network and experimental controls, and Sparsh prepares the paired run harness and audit report. Confirm these roles together.
