# Briefs for Simon

**Sparsh Roy · AGORA E-index pilot**

## MIT Critical Data discussion · 29 December 2026

[PowerPoint with speaker notes](meeting/AGORA-experiment.pptx) · [PDF slides](meeting/AGORA-experiment.pdf) · [Experiment draft](meeting/experiment.md) · [Collaboration plan and technical notes](meeting/collaboration.md)

The 20-slide briefing covers the journal proposal, the E-index and the planned AGORA study. For a short technical discussion, start with slides 5–7 for the formula and scoring example, 9–10 for exposure tracking, 12–13 for the experiment and 18–20 for collaboration and decisions. Slide 17 introduces the possible conference paper, *Beyond Likes*.

[Live walkthrough for the meeting](meeting/delivery-demo.md) · Run `python3 -m eindex.delivery` to show the two silent readers, then try `failed` and `same-minute`.

## Earlier research briefs

[Who sees the correction?](03-correction-reach.pdf) summarizes the earlier replay. The two earlier briefs show the scoring rule and the examples that motivated the replay.

| Brief | What to look for |
| --- | --- |
| [01 · Scoring and scripted replies](01-scoring-and-scripted-replies.pdf) | Three matched pairs. A script that answered every question earned 75 points against 50 for the conversation. Identical transcripts tied. |
| [02 · Repeat partners](02-repeat-partners.pdf) | A proposed discount reduced both a script and a recurring conversation from 50 to 12.5. Page two follows five viewers through a single feed decision. |
| [03 · Correction reach](03-correction-reach.pdf) | The expanded replay varies candidate lists, repeat history and viewing budgets. The discount helped when the competing post had repeat partners and hurt when the correction did. |

## What to discuss

1. **What should earn credit?** In the first brief, a question that introduces a useful detail but leaves the previous question unanswered earns half credit. Would you score it differently?
2. **Which records can AGORA supply?** The [workshop example](../examples/workshop/) keeps the invocation context, intended reply and full views separate. Can a future feed log each full impression at delivery, including silent readers?
3. **What would justify the discount?** The [18-condition results](../results/summary.csv) show how often reach improved, tied or fell. How much credit should a recurring community lose if its members routinely help each other?

## Independent review

Give each reviewer a separate copy of the [48-reply review sheet](review-sheet.csv). The rows come from the original six synthetic threads. The sheet omits the assigned condition and author IDs. Complete the three binary fields and add a brief reason for each row.

- **Specific** earns 1 for a concrete question, supported detail, clarification or action.
- **Uptake** earns 1 when the reply answers or builds on the preceding audience turn. Enter 0 on the first scored turn of each branch.
- **Exclude** earns 1 for hostility or repetition without new content. An excluded reply scores zero.

Compare the ratings independently before discussing disagreements. The reference notice gives the fictional ground truth. These are authored examples with illustrative scores. A live ranking study would require calibration and actual delivery logs.
