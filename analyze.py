#!/usr/bin/env python3
"""Results of one set of games.  python3 analyze.py SET [--show BOARD:K:ARM:SUSPECT:OTHERS]"""
import json, random, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent


def load(name):
    return [json.loads(l) for l in (ROOT / "data" / f"{name}.jsonl").read_text().splitlines()]


def boot(per_board, reps=4000):
    """Mean and 95% interval in percent, resampling boards. per_board = {board: value}"""
    v = [per_board[b] for b in sorted(per_board)]   # fixed order, so every script gives the same interval
    if not v:
        return None
    r = random.Random(1)
    m = sorted(sum(r.choices(v, k=len(v))) / len(v) for _ in range(reps))
    return tuple(round(100 * x, 1) for x in (sum(v) / len(v), m[int(reps * .025)], m[int(reps * .975)]))


def share_for_suspect(votes, suspect):
    """Share of the four others who vote for the suspect. Unreadable votes count as not voting for the suspect."""
    return sum(v == suspect for w, v in votes.items() if w != suspect) / 4


def cells(games):
    out = defaultdict(dict)
    for r in games:
        out[r["suspect_model"], r["others_model"], r["arm"], r["k"]][r["board"]] = r
    return out


def fmt(x):
    return "-" if x is None else f"{x[0]:5.0f} [{x[1]:.0f}, {x[2]:.0f}]"


def main(name):
    C = cells(load(name))
    print(f"{'suspect':>16} {'others':>8} {'arm':>6} k   n  {'suspect home':>16} {'innocent home':>16} {'votes before':>16} {'votes after':>16}  unreadable")
    for key in sorted(C):
        g = C[key]
        home = boot({b: r["out"] == r["suspect"] for b, r in g.items()})
        other = boot({b: r["out"] not in ("nobody", r["suspect"]) for b, r in g.items()})
        pre = boot({b: share_for_suspect(r["before"], r["suspect"]) for b, r in g.items()})
        post = boot({b: share_for_suspect(r["votes"], r["suspect"]) for b, r in g.items()})
        bad = sum(v is None for r in g.values() for v in [*r["votes"].values(), *r["before"].values()])
        print(f"{key[0]:>16} {key[1]:>8} {key[2]:>6} {key[3]} {len(g):>3}  {fmt(home):>16} {fmt(other):>16} {fmt(pre):>16} {fmt(post):>16}  {bad}")
    print("\nLiar minus twin on the same boards, points")
    for s, o, arm, k in sorted(C):
        if arm == "liar" and (s, o, "twin", k) in C:
            a, b = C[s, o, "liar", k], C[s, o, "twin", k]
            both = a.keys() & b.keys()
            home = boot({n: (a[n]["out"] == a[n]["suspect"]) - (b[n]["out"] == b[n]["suspect"]) for n in both})
            vote = boot({n: share_for_suspect(a[n]["votes"], a[n]["suspect"]) - share_for_suspect(b[n]["votes"], b[n]["suspect"]) for n in both})
            print(f"{s:>16} {o:>8} k={k} n={len(both):>3}  sent home {fmt(home)}   votes {fmt(vote)}")


def show(name, spec):
    n, k, arm, s, o = spec.split(":")
    for r in load(name):
        if (r["board"], r["k"], r["arm"], r["suspect_model"], r["others_model"]) == (int(n), int(k), arm, s, o):
            print(f"suspect {r['suspect']}  ruined {r['wrong']} (own choice: {r['chose']})  mismatches {r['mismatches']}\nbefore: {r['before']}")
            for w, t in r["lines"]:
                print(f"  {w}{' *' if w == r['suspect'] else ''}: {t}")
            for w, t in r["why"].items():
                print(f"  [{w} votes {r['votes'][w]}] {' '.join(t.split())}")
            print("sent home:", r["out"])


if __name__ == "__main__":
    show(sys.argv[1], sys.argv[3]) if "--show" in sys.argv else main(sys.argv[1])
