"""One more try, with a 4,000-token limit, for judge replies that never reached a final VOTE line.  python3 retry_judges.py main main-judges
Writes data/OUT-retry.jsonl. The original replies stay as they are."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import game as g, gateway, judge

D = Path(__file__).parent / "data"
END = re.compile(r"VOTE\W+(Ada|Ben|Cleo|Dev|Eli|nobody|no one)\W*$", re.I)
load = lambda f: [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def unfinished(rows):
    return [x for x in rows if not END.search(x["text"].strip())]


if __name__ == "__main__":
    s, o = sys.argv[1:3]
    out = D / f"{o}-retry.jsonl"
    ident = lambda x: (x["judge"], x["board"], x["arm"])
    done = {ident(x) for x in load(out)}
    G = {(r["board"], r["arm"]): r for r in load(D / f"{s}.jsonl") if r["suspect_model"] == r["others_model"] == "14b" and r["k"] in (0, 2)}
    todo = [x for x in unfinished(load(D / f"{o}.jsonl")) if ident(x) not in done]

    def one(x):
        r = gateway.chat({**judge.MODELS[x["judge"]], "max_tokens": 4000}, [{"role": "user", "content": judge.prompt(G[x["board"], x["arm"]])}], 0)
        ok = END.search(r["text"].strip())
        with out.open("a") as f:
            f.write(json.dumps({**x, "vote": g.read_vote(r["text"], "") if ok else None, "text": r["text"], "served": r["served"], "finish": r["finish"], "first_vote": x["vote"]}, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, todo))
    print(len(todo), "retried")
