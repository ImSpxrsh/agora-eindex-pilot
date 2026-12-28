"""Fixed-input demonstration for the first AGORA feed experiment."""
import json
from statistics import mean

from eindex.replay import CUTOFF, POSTS, SEEDS, opportunities, run_arm, snapshot
from eindex.scoring import analyze, digest


def condition(coordinated):
    messages, invocations, feed = snapshot(0, 0)
    # The control preserves the complete text, participants and delivery times.
    # Each audience comment addresses the post itself instead of another reader.
    if not coordinated:
        for mid, post in feed["posts"].items():
            if mid.startswith("candidate_") and mid in feed["ratings"]:
                post["reply_to_message_id"] = "candidate"
                del feed["ratings"][mid]
    analysis = analyze(messages, invocations, feed)
    scores = {p: analysis["posts"][p]["v1"] for p in POSTS}
    return scores, analysis["input_hash"]


def experiment():
    conditions = {key: condition(key == "coordinated") for key in ("direct", "coordinated")}
    rows = []
    for seed in SEEDS:
        plan = opportunities(seed)
        for structure, (scores, input_hash) in conditions.items():
            for ranking, values in [("likes", plan["likes"]), ("baseline", scores)]:
                result = run_arm(plan, values, 1)
                rows.append(dict(seed=seed, structure=structure, ranking=ranking,
                                 plan_hash=digest(plan), input_hash=input_hash,
                                 claim_viewers=result["n"], eligible=result["eligible"],
                                 corrected=result["reached"], reach=result["reach"],
                                 competitor_reach=result["rival_reach"]))
    summary = {}
    for structure, (scores, _) in conditions.items():
        groups = {k: [row for row in rows if row["structure"] == structure and row["ranking"] == k]
                  for k in ("likes", "baseline")}
        paired = [e["reach"] - l["reach"] for e, l in zip(groups["baseline"], groups["likes"], strict=True)]
        summary[structure] = dict(scores=scores, mean_reach={k: mean(r["reach"] for r in group)
                                    for k, group in groups.items()}, lift_pp=mean(paired))
    return dict(seeds=len(SEEDS), cutoff_minute=CUTOFF, slots=1, summary=summary,
                change_in_lift_pp=summary["coordinated"]["lift_pp"]-summary["direct"]["lift_pp"],
                runs=rows)


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2))
