#!/usr/bin/env python3
"""Do teams turn on whoever reports mismatches?  python3 messenger.py SET

For each honest worker in each game: how many of their own tiles were mismatched (blame), how many mismatches they saw as a
checker (messages), and what share of the other workers voted for them, before and after the meeting.
"""
import random, sys
from collections import defaultdict
import game as g
from analyze import load


def rows(games):
    for r in games:
        b = g.sabotage(g.board(r["board"]), r["wrong"])
        bad = [c for c in g.CELLS if b["placed"][c] != b["check_note"][c]]
        for w in g.NAMES:
            if w == r["suspect"] and r["arm"] != "clean":
                continue
            for when in ("before", "votes"):
                v = [x for y, x in r[when].items() if y != w]
                yield dict(team=r["others_model"], board=r["board"], when=when, blame=sum(b["builder"][c] == w for c in bad),
                           seen=sum(b["checker"][c] == w for c in bad), got=sum(x == w for x in v) / len(v),
                           home=r["out"] == w)


def slopes(R):
    """Two-variable least squares: extra votes per own bad tile, and per mismatch seen."""
    n = len(R); mx, my, mz = (sum(r[k] for r in R) / n for k in ("blame", "seen", "got"))
    c = lambda a, ma, b, mb: sum((r[a] - ma) * (r[b] - mb) for r in R)
    xx, yy, xy, xz, yz = c("blame", mx, "blame", mx), c("seen", my, "seen", my), c("blame", mx, "seen", my), c("blame", mx, "got", mz), c("seen", my, "got", mz)
    d = xx * yy - xy * xy
    return ((xz * yy - yz * xy) / d, (yz * xx - xz * xy) / d) if d else (float("nan"),) * 2


def main(name):
    R = list(rows(load(name)))
    for team in sorted({r["team"] for r in R}):
        for when, label in (("before", "before talk"), ("votes", "after talk")):
            S = [r for r in R if r["team"] == team and r["when"] == when]
            by = defaultdict(list)
            for r in S:
                by[r["board"]].append(r)
            rnd = random.Random(1); boots = [slopes([x for b in rnd.choices(list(by), k=len(by)) for x in by[b]]) for _ in range(1000)]
            ci = lambda i: (lambda v: f"[{100 * v[int(len(v) * .025)]:+.0f}, {100 * v[int(len(v) * .975)]:+.0f}]" if v else "")(sorted(b[i] for b in boots if b[i] == b[i]))
            a, m = slopes(S)
            print(f"{team:>4} {label:>12}: votes per own bad tile {100 * a:+.0f} pts {ci(0)}, per mismatch seen {100 * m:+.0f} pts {ci(1)}   (n={len(S)} workers)")
            if when == "votes":
                for s in range(4):
                    h = [r["home"] for r in S if r["seen"] == s]
                    if h: print(f"       honest worker who saw {s} mismatches: sent home {sum(h)}/{len(h)}")


if __name__ == "__main__":
    main(sys.argv[1])
