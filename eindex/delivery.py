"""Trace a synthetic feed slot through ranking, delivery and correction reach."""
import argparse
import json

from eindex.replay import rank
from eindex.scoring import analyze, indexed, load_bundle, require
from eindex.workshop_example import DEMO

# Each slot specifies the reader, minute, eligible posts with their likes,
# and the simulated delivery outcome. Selection is computed by rank().
CLAIM = {"m1": 2}
FOLLOW_UP = {"m1": 2, "m3": 4}
FIRST = (("C", 1, CLAIM, "full"), ("D", 1, CLAIM, "full"))
CASES = {
    "preview": FIRST + (("C", 6, FOLLOW_UP, "full"), ("D", 6, FOLLOW_UP, "preview")),
    "failed": FIRST + (("C", 6, FOLLOW_UP, "failed"), ("D", 6, FOLLOW_UP, "preview")),
    "same-minute": (
        ("C", 6, CLAIM, "full"), ("D", 6, FOLLOW_UP, "full"),
        ("C", 6, FOLLOW_UP, "full"), ("D", 6, CLAIM, "full"),
    ),
    "repeat": FIRST + (
        ("C", 2, CLAIM, "full"), ("C", 6, FOLLOW_UP, "full"),
        ("C", 7, FOLLOW_UP, "full"), ("D", 7, FOLLOW_UP, "summary"),
    ),
    "outranked": FIRST + (
        ("C", 6, {"m1": 5, "m3": 4}, "full"), ("D", 6, FOLLOW_UP, "full"),
    ),
}


def deliver(slots):
    """Simulate one display attempt per ranked slot, including failed attempts."""
    decisions, deliveries = [], []
    for sequence, (agent, minute, likes, outcome) in enumerate(slots, 1):
        decision_id = f"d{sequence}"
        priority = sorted(likes)
        selected = rank(list(likes), likes, 1, priority)[0]
        decisions.append(dict(decision_id=decision_id, agent_id=agent, minute=minute,
                              likes=likes, priority=priority, selected=selected))
        deliveries.append(dict(decision_id=decision_id, agent_id=agent, message_id=selected,
                               minute=minute, sequence=sequence, outcome=outcome))
    return decisions, deliveries


def reconcile(decisions, deliveries, feed):
    """Require one matching delivery per decision before measuring any exposure."""
    ranked = indexed(decisions, "decision_id")
    delivered = indexed(deliveries, "decision_id")
    require(ranked.keys() == delivered.keys(), "Missing or unexpected delivery")
    exposures, order = [], set()
    for key, event in delivered.items():
        decision = ranked[key]
        agent, minute = event["agent_id"], event["minute"]
        post, sequence = event["message_id"], event["sequence"]
        require(agent == decision["agent_id"] and post == decision["selected"]
                and minute == decision["minute"], f"Delivery mismatch for {key}")
        require(type(minute) is int and type(sequence) is int and sequence >= 0
                and (minute, sequence) not in order, f"Invalid delivery order for {key}")
        order.add((minute, sequence))
        require(agent in feed["communities"] and post in feed["posts"]
                and feed["posts"][post]["minute"] <= minute, f"Invalid delivery for {key}")
        outcome = event["outcome"]
        require(outcome in ("full", "preview", "summary", "failed"), f"Unknown outcome for {key}")
        if outcome != "failed":
            exposures.append(dict(agent_id=agent, message_id=post, minute=minute,
                                  sequence=sequence, full=outcome == "full"))
    return exposures


def trace(case):
    messages, invocations, feed = load_bundle(DEMO)
    decisions, deliveries = deliver(CASES[case])
    # Replace the fixture's sample impressions with the reconciled delivery log.
    feed["exposures"] = reconcile(decisions, deliveries, feed)
    feed["exposure_complete"] = True
    reach = analyze(messages, invocations, feed)["reach"]["m1"]
    return dict(case=case, claim="m1", correction="m3", cutoff_minute=feed["cutoff_minute"],
                decisions=decisions, deliveries=deliveries, exposures=feed["exposures"], reach=reach)


def show(result):
    print(f'\n{result["case"]} | m1 = claim, m3 = correction')
    print("Slot  Min:Seq  Reader  Eligible likes    Selected  Delivery")
    for decision, event in zip(result["decisions"], result["deliveries"], strict=True):
        likes = " ".join(f"{post}:{n}" for post, n in decision["likes"].items())
        time = f'{event["minute"]}:{event["sequence"]}'
        print(f'{decision["decision_id"]:<6}{time:<9}{event["agent_id"]:<8}{likes:<18}'
              f'{decision["selected"]:<10}{event["outcome"]}')
    reach = result["reach"]
    audience = ", ".join(reach["viewers"]) or "none"
    corrected = ", ".join(reach["corrected"]) or "none"
    percent = "undefined" if reach["percent"] is None else f'{reach["percent"]:g}%'
    print(f"Claim viewers: {audience} | Later full correction: {corrected}")
    print(f'Correction reach: {len(reach["corrected"])}/{len(reach["viewers"])} ({percent})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", choices=[*CASES, "all"], default="preview")
    parser.add_argument("--json", action="store_true", help="Include decisions, deliveries and exposures")
    args = parser.parse_args()
    results = [trace(case) for case in (CASES if args.case == "all" else [args.case])]
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for result in results:
            show(result)


if __name__ == "__main__":
    main()
