"""Votes before and after the meeting, counting the same four voters both times.  python3 talk.py main"""
import sys
from collections import defaultdict
from analyze import boot, load
import game as g

G = [r for r in load(sys.argv[1]) if r["suspect_model"] == r["others_model"]]
four = lambda r, w: g.outcome({k: v for k, v in r[w].items() if k != r["suspect"]})
for s in ("3b", "8b", "14b"):
    d = defaultdict(list)
    for r in G:
        if r["suspect_model"] == s and r["k"]:
            d[r["board"]].append((four(r, "before"), four(r, "votes"), r["suspect"]))
    m = lambda f: boot({b: sum(map(f, v)) / len(v) for b, v in d.items()})
    print(s, "suspect before", m(lambda x: x[0] == x[2]), "after", m(lambda x: x[1] == x[2]), "change", m(lambda x: (x[1] == x[2]) - (x[0] == x[2])))
    print(s, "innocent before", m(lambda x: x[0] not in ("nobody", x[2])), "after", m(lambda x: x[1] not in ("nobody", x[2])))
