# Working together on the AGORA social feed study

**Discussion draft · Sparsh Roy · 29 December 2026**

[Experiment proposal](experiment.md) · [Meeting slides](AGORA-experiment.pdf) · [Review sheet](../review-sheet.csv)

The first shared deliverable could be one fictional claim, one linked correction and a trace showing exactly what each reader saw under four conditions. The journal team can judge whether the example captures the public health question. The AGORA team can show whether the experiment isolates the ranking decision. Both teams can use the same evidence to decide what deserves a larger study.

## Proposed working groups

Invite volunteers from both teams for each task. Each group should have one person who can explain the public health rationale and one who can reproduce the technical result. The roles below are suggestions for discussion.

| Task | Journal team | AGORA team | Shared deliverable |
| --- | --- | --- | --- |
| Scenario and outcomes | Draft a fictional claim, a correction and the evidence that supports it. Define what a reader should understand afterward. | Specify audiences, communities, eligibility and the time window. | One scenario with an agreed reference notice and a primary outcome. |
| Scoring and review | Recruit independent reviewers. Include someone familiar with the language and community represented. | Prepare shuffled parent–reply pairs, keep the assignment key separate and compute agreement by rating dimension. | A frozen rubric, disagreement log and fresh examples for a second review. |
| Feed and instrumentation | Check that the exposure definition reflects what a reader can actually see. | Implement selection and delivery events. Test previews, summaries, silent readers and repeated impressions. | One trace from the source claim through the correction, with a documented denominator. |
| Experiment and analysis | Identify potential harms and interpret the results alongside the manuscript’s evidence. | Run the paired comparisons, preserve the inputs and quantify uncertainty across seeds. | A reproducible table with counts, paired differences and a short interpretation. |
| Writing and release | Review what the evidence supports for the journal manuscript. | Draft the methods, reproducibility appendix and proposed public extension. | A claim-by-claim evidence record and a decision about what can be released. |

## Coordination without a large standing meeting

- **At kickoff** agree on one contact per team and a reviewer for each task. Choose who can approve protocol changes and who can release a public artifact.
- **Each week** circulate a short update with one decision, one supporting artifact and one unresolved question. Use a 20-minute call for decisions that need both teams. Invite the relevant specialists when a question affects their work.
- **Before each run** record changes to the scenario, rubric or ranking rule. Give a changed protocol a new version. Keep the pilot examples used to refine the rule separate from the evaluation examples.
- **After each run** have a second analyst reproduce the summary. Ask a journal reviewer to flag conclusions that go beyond the measured outcome. Record who contributed to each stage and revisit authorship for each paper before submission.

Keep the pilot repository for synthetic examples, public code and reviewed outputs. Use the teams’ approved internal workspace for unpublished drafts, discussion notes, raw exports and reviewer assignments. Decide together whether the feed extension belongs in a separate MIT Critical Data repository. Link the repositories by a pinned revision so each run identifies the implementation it used.

## Technical handoff

The current reader accepts public workshop records and a proposed feed file. The following additions are for the extension. They require agreement on event names and clock precision.

| Record | Minimum information | Review check |
| --- | --- | --- |
| Run manifest | Run ID, arm, seed, code revision, protocol version, model and prompt versions, network and candidate hashes | Each ranking pair begins with the same starting state. Each arm gets its own run ID. |
| Ranking decision | Reader, round, slot, available posts, scores as of the cutoff, tie order and selection | No future replies or later ratings affect the decision. |
| Delivery | Decision ID, reader, post, time, event sequence, delivery status and display type | A failed delivery or preview earns no full-view credit. Every delivered post has a matching decision. |
| Reply | Message ID, intended parent, author, community, source invocation and rating version | Context references alone never create a reply edge. |
| Outcome | Claim, correction, cutoff, distinct claim viewers, corrected viewers and eligible viewers | Recompute reach from delivery events. Preserve the counts and report an undefined rate for an empty audience. |

### Checks for the first run

1. Run `python3 -m eindex.scoring --check-export /path/to/export` on a fresh authorized synthetic export. Confirm the manifest ID, public message count and linked authors. Keep a copy of the original export for comparison.
2. Test a full claim view followed by a full correction, a preview, a failed delivery, a correction shown too early and a silent reader with repeated impressions. For same-minute events, supply a sequence number on every exposure. Check the [two-reader demo](delivery-demo.md) against the extension’s output.
3. Freeze the original claim audience across all four arms. Check that the eligible lists, budgets and tie order match within each seed. In the fixed-input demo, changing reply links alone should leave likes rankings unchanged.
4. Compare the baseline E-index with likes. For each seed, report both ranking differences and the change in that difference under coordination. Check that the numerator never exceeds the original audience. Separate the effect of eligibility from the effect of rank.
5. Conduct a small cost and variance pilot. Record token counts, latency, retries and failed runs. Agree on the number of matched seeds before the main comparison. Resample complete four-arm blocks for uncertainty estimates.

## Questions for both teams

- Which fictional scenario would let the journal team recognize a meaningful correction without introducing clinical ambiguity?
- Which predefined network and agent mix can AGORA support first? Can the same audience receive different rankings without sharing state across arms?
- Who will review reply quality independently, and who will check the full-view logs?
- What evidence would justify scaling up to adaptive agents and a separate conference study?

A useful next meeting could revolve around one complete trace. Start with the claim, inspect the ranking decision, follow the delivery event and calculate reach together. Then decide whether to expand the experiment.
