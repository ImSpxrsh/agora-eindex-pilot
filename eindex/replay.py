"""Matched, offline feed decisions. Run from the project root with python3 -m eindex.replay."""
import csv
import json
from pathlib import Path
from random import Random
from statistics import mean

from eindex.scoring import analyze, digest, load_bundle
from eindex.workshop_example import example

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
BASE = ROOT / "examples" / "histories"
HISTORIES = {0: "fresh_script", 1: "one_repeat", 3: "three_repeats"}
POSTS = ("candidate", "correction", "notice0", "notice1", "notice2")
RULES = ("likes", "v1", "v2")
SEEDS = range(64)
CUTOFF = 109
AUDIENCE = [f"reader_{i:02}" for i in range(64)]


def snapshot(rival, correction):
    """Start with an existing v2 history. Independently vary the editor's previous pairs."""
    messages, invocations, feed = load_bundle(BASE / HISTORIES[rival])
    feed["cutoff_minute"] = CUTOFF
    feed["exposures"] = [v for v in feed["exposures"] if v["minute"] <= CUTOFF
                         and v["message_id"] != "claim"]
    feed["communities"].update({a: "north" if i % 2 == 0 else "south"
                                for i, a in enumerate(AUDIENCE)})
    # Earlier editor posts use a single pair, with the same four-turn threshold as v2.
    # Separate authors and pairs keep the rival and correction histories independent.
    past = [
        ("Clinic notice about the side entrance", "Is the east entrance open?",
         "Yes. Which street is it on?", "Pine Street. Does the map show it?", "Yes, the revised map shows Pine."),
        ("Clinic notice about the shuttle", "Does the shuttle stop at the library?",
         "Yes. Which stop comes first?", "The station. Is it on the timetable?", "Yes, it is listed first."),
        ("Clinic notice about the desk", "When does registration close?",
         "At noon. Is the desk open on Saturday?", "Yes. Is it the same desk?", "Yes, the sign says desk two.")
    ]
    notices = [
        ("Library event", "Is the reading room open?", "Yes. Is the lift working?",
         "Yes. Which entrance should we use?", "Use the north door."),
        ("New bus route", "Is the south stop open?", "Yes. Does the bus stop at the bridge?",
         "It stops there. Is the bridge marked?", "Yes, the map lists both stops."),
        ("Community garden", "Can we borrow tools?", "Yes. Where are they kept?",
         "In the shed. Who has the key?", "The coordinator has a spare.")
    ]
    for i, lines in enumerate(past + notices):
        if i < 3:
            pair = "EF" if i < correction else ("GH", "IJ", "KL")[i]
            root, creator = f"editor_{i}", "editor"
        else:
            pair = ("MN", "OP", "GI")[i-3]
            root, creator = f"notice{i-3}", f"publisher{i}"
            feed["communities"][creator] = "north"
        parent = None
        for j, text in enumerate((lines[0], "I have a question about the notice.", *lines[1:])):
            mid = root if j == 0 else f"{root}_{j}"
            author = creator if j == 0 else pair[(j-1) % 2]
            minute = (-60 + 20*i if i < 3 else 65 + 12*(i-3)) + 2*j
            iid = "i_" + mid if j >= 2 else None
            messages[mid] = dict(run_id=feed["run_id"], channel="public", message_id=mid,
                                 sender_agent_id=author, content=text, source_invocation_id=iid)
            feed["posts"][mid] = dict(minute=minute, reply_to_message_id=parent)
            if j:
                feed["exposures"].append(dict(agent_id=author, message_id=parent, minute=minute-1, full=True))
            if iid:
                feed["ratings"][mid] = "10" if j == 2 or (i == 4 and j == 4) else "11"
                invocations[iid] = dict(run_id=feed["run_id"], channel="public", invocation_id=iid,
                                        agent_id=author, output_message_id=mid,
                                        context_message_ids=[root, parent])
            parent = mid
    for seq, mid in enumerate(sorted(messages, key=lambda m: feed["posts"][m]["minute"]), 1):
        messages[mid]["sequence"] = seq
    feed["exposures"].sort(key=lambda v: v["minute"])
    return messages, invocations, feed


def opportunities(seed):
    """Freeze one opportunity list across all policies, histories and slot budgets."""
    rng = Random(seed)
    likes = {p: rng.randint(1, 20) for p in POSTS}
    viewers, menus = [], {}
    for agent in AUDIENCE:
        if rng.random() < 0.75:
            viewers.append(agent)
        menu = [p for p in POSTS if rng.random() < (0.8 if p == "correction" else 0.6)]
        if not menu:
            menu.append("notice0")
        menus[agent] = menu
    claim_views = [dict(agent_id=a, message_id="claim", minute=61, full=True) for a in viewers]
    # Generate the tie order independently of the assignment and the exposure draw.
    priority = Random(10000 + seed).sample(list(POSTS), len(POSTS))
    return dict(seed=seed, likes=likes, claim_views=claim_views, menus=menus, priority=priority)


def rank(menu, scores, budget, priority):
    return sorted(menu, key=lambda p: (-scores[p], priority.index(p)))[:budget]


def run_arm(plan, scores, budget):
    """Compute exposure outcomes independently of the ranking inputs."""
    viewers = {v["agent_id"] for v in plan["claim_views"] if v["full"] and v["minute"] <= CUTOFF}
    eligible, reached, rival, impressions = set(), set(), set(), []
    for agent, menu in plan["menus"].items():
        selected = rank(menu, scores, budget, plan["priority"])
        impressions.extend(dict(agent_id=agent, message_id=p, full=True, minute=CUTOFF+1)
                           for p in selected)
        if agent in viewers:
            if "correction" in menu:
                eligible.add(agent)
            if "correction" in selected:
                reached.add(agent)
            if "candidate" in selected:
                rival.add(agent)
    return dict(n=len(viewers), eligible=len(eligible), reached=len(reached), rival=len(rival),
                reach=100*len(reached)/len(viewers) if viewers else None,
                rival_reach=100*len(rival)/len(viewers) if viewers else None,
                impressions=impressions, corrected=sorted(reached))


def write_json(name, value):
    (RESULTS / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def write_csv(name, rows):
    with (RESULTS / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    summary = []
    for rival in HISTORIES:
        for correction in HISTORIES:
            for slots in (1, 2):
                group = [r for r in rows if (r["rival_history"], r["correction_history"], r["slots"])
                         == (rival, correction, slots)]
                differences = [r["v2_reach"]-r["v1_reach"] for r in group]
                summary.append(dict(rival_history=rival, correction_history=correction, slots=slots,
                                    seeds=len(group), availability=mean(100*r["eligible"]/r["n"] for r in group),
                                    likes=mean(r["likes_reach"] for r in group),
                                    baseline=mean(r["v1_reach"] for r in group),
                                    discount=mean(r["v2_reach"] for r in group),
                                    delta_pp=mean(differences),
                                    ties_correction_first_pp=mean(r["first_delta"] for r in group),
                                    ties_correction_last_pp=mean(r["last_delta"] for r in group),
                                    improved=sum(d > 0 for d in differences),
                                    tied=sum(d == 0 for d in differences),
                                    worsened=sum(d < 0 for d in differences)))
    return summary


def main():
    RESULTS.mkdir(exist_ok=True)
    example()
    plans = [opportunities(seed) for seed in SEEDS]
    rows, traces, snapshots = [], [], {}
    for rival in HISTORIES:
        for correction in HISTORIES:
            messages, invocations, feed = snapshot(rival, correction)
            result = analyze(messages, invocations, feed)
            scores = {k: {p: result["posts"][p][k] for p in POSTS} for k in ("v1", "v2")}
            snapshots[f"{rival}_{correction}"] = dict(input_hash=result["input_hash"], scores=scores,
                                                      posts=result["posts"])
            for plan in plans:
                for slots in (1, 2):
                    row = dict(seed=plan["seed"], rival_history=rival, correction_history=correction,
                               slots=slots, plan_hash=digest(plan), snapshot_hash=result["input_hash"])
                    arms = {k: run_arm(plan, s, slots) for k, s in dict(scores, likes=plan["likes"]).items()}
                    row.update(n=arms["likes"]["n"], eligible=arms["likes"]["eligible"])
                    for k in RULES:
                        row.update({k+"_"+field: arms[k][field] for field in ("reached","reach","rival_reach")})
                    # Bound the effect of tie-breaking by placing the correction first or last.
                    remaining = [p for p in plan["priority"] if p != "correction"]
                    for name, order in [("first", ["correction"] + remaining),
                                        ("last", remaining + ["correction"])]:
                        alternate = dict(plan, priority=order)
                        row[name+"_delta"] = (run_arm(alternate, scores["v2"], slots)["reach"]
                                              - run_arm(alternate, scores["v1"], slots)["reach"])
                    rows.append(row)
                    if plan["seed"] == 0 and slots == 1 and (rival, correction) in [(3,0),(0,3)]:
                        for arm in arms.values():
                            events = feed["exposures"] + plan["claim_views"] + arm["impressions"]
                            replay = analyze(messages, invocations, dict(feed, cutoff_minute=110, exposures=events))
                            check = replay["reach"]["claim"]
                            if check["corrected"] != arm["corrected"] or check["percent"] != arm["reach"]:
                                raise ValueError("Replay and full log disagree")
                        traces.append(dict(row=row, arms=arms))
    write_json("plans.json", plans)
    write_json("snapshots.json", snapshots)
    write_json("example_traces.json", traces)
    write_csv("paired_runs.csv", rows)
    write_csv("summary.csv", summarize(rows))
    print(f"{len(rows)} matched comparisons, {len(rows)*len(RULES)} primary policy runs")


if __name__ == "__main__":
    main()
