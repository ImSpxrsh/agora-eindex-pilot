"""Simon's three records plus explicitly marked, fictional feed annotations."""
import json
from pathlib import Path

from agora_v2.eindex import read_bundle

HERE = Path(__file__).resolve().parent
DEMO = HERE / "simon_example"


def example():
    DEMO.mkdir(exist_ok=True)
    # The three quoted workshop records. Extra fields are local to this example.
    messages = [
        {"message_id": "m1", "sender_agent_id": "A", "content": "The vote is Friday."},
        {"message_id": "m2", "sender_agent_id": "B", "source_invocation_id": "i2",
         "content": "The notice says Thursday. Where did you see Friday?"},
    ]
    invocation = {"invocation_id": "i2", "agent_id": "B", "context_message_ids": ["m1"],
                  "output_message_id": "m2"}
    # The question in m2 is not itself designated a verified correction.
    messages.append({"message_id": "m3", "sender_agent_id": "R",
                     "content": "Correction. The vote is Thursday according to the notice."})
    for name, rows in [("messages", messages), ("invocations", [invocation])]:
        out = []
        for i, row in enumerate(rows, 1):
            record = dict(row, run_id="vote_demo", channel="public", sequence=i)
            out.append(json.dumps(record))
        (DEMO / (name + ".jsonl")).write_text("\n".join(out) + "\n")

    def view(agent, post, minute, full=True):
        return dict(agent_id=agent, message_id=post, minute=minute, full=full)

    feed = dict(
        run_id="vote_demo", cutoff_minute=10, exposure_complete=True,
        communities={"A": "north", "B": "south", "C": "north", "D": "south", "R": "notice"},
        posts={"m1": dict(minute=0, reply_to_message_id=None),
               "m2": dict(minute=2, reply_to_message_id="m1"),
               "m3": dict(minute=5, reply_to_message_id=None, corrects_message_id="m1")},
        ratings={}, exposures=[
            view("C", "m1", 1), view("D", "m1", 1), view("C", "m1", 2),
            view("C", "m3", 6), view("D", "m3", 6, False), view("B", "m3", 7)])
    (DEMO / "feed.json").write_text(json.dumps(feed, indent=2) + "\n")
    result = read_bundle(DEMO)
    (DEMO / "analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    print(json.dumps(example(), indent=2))
