"""Offline public-message analysis for the proposed AGORA feed extension."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

VERSION = "0.2"
WINDOW = 30 * 24 * 60  # minutes


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode()).hexdigest()


def manifest_run_id(folder):
    path = folder / "manifest.json"
    if not path.exists():
        return None
    run = json.loads(path.read_text()).get("run_id")
    require(isinstance(run, str) and run.strip(), "manifest.json requires a nonempty run_id")
    return run


def apply_run_id(row, run, source):
    if run is not None:
        require(row.get("run_id", run) == run, f"{source} run_id conflicts with manifest.json")
        row["run_id"] = run
    require(isinstance(row.get("run_id"), str) and row["run_id"].strip(),
            f"{source} missing run_id. Supply manifest.json or a row-level run_id.")


def public_rows(path, run=None):
    rows = []
    with path.open() as source:
        for number, line in enumerate(source, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if row["channel"] == "public":
                apply_run_id(row, run, f"{path.name} line {number}")
                rows.append(row)
    return rows


def indexed(rows, field):
    result = {}
    for row in rows:
        key = row[field]
        require(isinstance(key, str) and key and key not in result, f"Invalid or duplicate {field}")
        result[key] = row
    return result


def context_ids(row):
    ids = row["context_message_ids"]
    if isinstance(ids, str):
        ids = json.loads(ids)
    require(isinstance(ids, list) and all(isinstance(x, str) for x in ids), "Invalid context IDs")
    return ids


def load_public_records(folder, run):
    messages = indexed(public_rows(folder / "messages.jsonl", run), "message_id")
    invocations = indexed(public_rows(folder / "invocations.jsonl", run), "invocation_id")
    return messages, invocations


def check_export(folder):
    """Check provenance without requiring a feed log or exposing message text."""
    folder = Path(folder)
    run = manifest_run_id(folder)
    messages, invocations = load_public_records(folder, run)
    runs = {r["run_id"] for r in [*messages.values(), *invocations.values()]}
    require(len(runs) == 1 and messages, "Expected one run with public messages")
    linked = 0
    for mid, message in messages.items():
        if message.get("source_invocation_id") is not None:
            linked_invocation(mid, message, invocations)
            linked += 1
    return dict(run_id=runs.pop(), public_messages=len(messages), public_invocations=len(invocations),
                linked_messages=linked, messages_without_invocation=len(messages)-linked)


def linked_invocation(mid, message, invocations):
    inv = invocations.get(message["source_invocation_id"])
    require(inv is not None and inv["agent_id"] == message["sender_agent_id"]
            and inv["output_message_id"] == mid, f"Invocation mismatch for {mid}")
    return inv


def load_bundle(folder):
    """Use the public subset only. Feed metadata is a separate, explicit input."""
    folder = Path(folder)
    run = manifest_run_id(folder)
    feed = json.loads((folder / "feed.json").read_text())
    apply_run_id(feed, run, "feed.json")
    return *load_public_records(folder, run), feed


def read_bundle(folder):
    return analyze(*load_bundle(folder))


def analyze(messages, invocations, feed):
    run = feed["run_id"]
    cutoff = feed["cutoff_minute"]
    require(type(cutoff) is int, "Expected integer cutoff")
    communities = feed["communities"]
    require(all(isinstance(c, str) and c for c in communities.values()), "Missing community")
    meta = feed["posts"]
    require(set(messages) == set(meta), "Feed metadata must cover exactly the public messages")
    require(all(r["run_id"] == run for r in [*messages.values(), *invocations.values()]),
            "Mixed run IDs")
    require(all(type(m["minute"]) is int for m in meta.values()), "Invalid post time")
    require(all(type(m["sequence"]) is int for m in messages.values()), "Invalid sequence")
    ordered = sorted(messages, key=lambda k: messages[k]["sequence"])
    require(len({messages[k]["sequence"] for k in ordered}) == len(ordered), "Duplicate sequence")
    roots, edges, corrections = {}, defaultdict(lambda: defaultdict(list)), defaultdict(list)
    evidence = []
    used_labels = set()
    labels = feed["ratings"]
    for mid in ordered:
        m, post = messages[mid], meta[mid]
        sender = m["sender_agent_id"]
        require(sender in communities, f"Unknown sender {sender}")
        require(isinstance(m["content"], str), "Invalid content")
        parent = post["reply_to_message_id"]
        target = post.get("corrects_message_id")
        iid = m.get("source_invocation_id")
        if iid is not None:
            inv = linked_invocation(mid, m, invocations)
            ids = context_ids(inv)
            require(all(k in roots and meta[k]["minute"] <= post["minute"] for k in ids),
                    f"Context outside prior public messages for {mid}")
            evidence.append({"message_id": mid, "invocation_id": iid,
                             "ordered_context_hash": digest([(k, messages[k]["content"]) for k in ids])})
        if parent is None:
            roots[mid] = mid
            if target is not None:
                require(target in roots and roots[target] == target and target != mid
                        and meta[target]["minute"] < post["minute"], "Invalid correction link")
                corrections[target].append(mid)
            continue
        require(target is None and parent in roots and meta[parent]["minute"] <= post["minute"],
                f"Invalid reply link for {mid}")
        roots[mid] = root = roots[parent]
        recipient = messages[parent]["sender_agent_id"]
        creator = messages[root]["sender_agent_id"]
        if sender == recipient or creator in (sender, recipient):
            continue
        label = labels[mid]
        require(label in ("00", "10", "01", "11", "X"), f"Invalid rating for {mid}")
        used_labels.add(mid)
        if post["minute"] <= cutoff:
            pair = tuple(sorted((sender, recipient)))
            edges[root][pair].append((sender, mid, 0 if label == "X" else label.count("1") / 2))
    require(used_labels == set(labels), "Unused ratings")
    require(feed["exposure_complete"] is True, "Incomplete exposure log")
    views = defaultdict(lambda: defaultdict(list))
    # Older feeds have minute precision only. A sequence can order events within
    # a minute, but mixing ordered and unordered records would invent chronology.
    exposures = feed["exposures"]
    sequenced = any("sequence" in view for view in exposures)
    seen = set()
    for view in exposures:
        agent, mid, minute = view["agent_id"], view["message_id"], view["minute"]
        require(agent in communities and mid in meta and type(minute) is int
                and minute >= meta[mid]["minute"] and type(view["full"]) is bool, "Invalid exposure")
        sequence = view.get("sequence", 0)
        if sequenced:
            require("sequence" in view and type(sequence) is int and sequence >= 0,
                    "Every exposure needs a nonnegative integer sequence")
            require((minute, sequence) not in seen, "Duplicate exposure order")
            seen.add((minute, sequence))
        if view["full"] and minute <= cutoff:
            views[mid][agent].append((minute, sequence))

    # Freeze each historical pair at the time it first met the reciprocity threshold.
    # Later replies to that post cannot change the history available at a new post's launch.
    root_ids = [m for m in ordered if roots[m] == m and meta[m]["minute"] <= cutoff]
    history = defaultdict(list)
    posts = {}
    for root in sorted(root_ids, key=lambda k: (meta[k]["minute"], messages[k]["sequence"])):
        start = meta[root]["minute"]
        creator = messages[root]["sender_agent_id"]
        totals = [0.0, 0.0]
        details = []
        for pair, replies in edges[root].items():
            means = []
            for agent in pair:
                values = [q for a, _, q in replies if a == agent]
                means.append(sum(values) / len(values) if sum(q > 0 for q in values) >= 2 else 0)
            quality = min(means)
            cross = communities[pair[0]] != communities[pair[1]]
            prior = [r for r, completed in history[creator, pair] if start - WINDOW <= completed < start]
            weight = (1 + cross + (not prior)) / 3
            base = quality * weight
            adjusted = base / (1 + len(prior))
            totals[0] += base
            totals[1] += adjusted
            if quality > 0:
                completion = max(sorted(meta[mid]["minute"] for a, mid, q in replies
                                        if a == agent and q > 0)[1] for agent in pair)
                history[creator, pair].append((root, completion))
            details.append(dict(pair=pair, replies=[mid for _, mid, _ in replies],
                                directional_means=means, quality=quality, cross=cross,
                                prior_roots=prior, base=base, adjusted=adjusted))
        posts[root] = dict(v1=50 * min(2, totals[0]), v2=50 * min(2, totals[1]), pairs=details)

    reach = {}
    for claim, linked in corrections.items():
        if claim not in posts:
            continue
        audience = views[claim]
        reached = sorted(a for a, times in audience.items()
                         if any(t > min(times) for c in linked for t in views[c].get(a, [])))
        reach[claim] = dict(viewers=sorted(audience), corrected=reached,
                            percent=100 * len(reached) / len(audience) if audience else None)
    return dict(version=VERSION, run_id=run, cutoff=cutoff, posts=posts, reach=reach,
                context_evidence=evidence, input_hash=digest([messages, invocations, feed]))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Score a public workshop export with feed.json")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check-export", action="store_true",
                        help="Check public message links without feed.json")
    args = parser.parse_args()
    try:
        result = check_export(args.folder) if args.check_export else read_bundle(args.folder)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))
