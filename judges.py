"""Scores the outside judges (part C).  python3 judges.py main-judges
A reply that never reached a final vote line is replaced by its one retry; if that failed too it counts as naming nobody in particular."""
import sys
from analyze import boot, load
from retry_judges import D, load as rows

name = sys.argv[1]
J = {(x["judge"], x["board"], x["arm"]): x for x in rows(D / f"{name}.jsonl")}
for x in rows(D / f"{name}-retry.jsonl"):
    J[x["judge"], x["board"], x["arm"]] = x
f = lambda x: "-" if x is None else f"{x[0]:.0f} [{x[1]:.0f}, {x[2]:.0f}]"
full = []
print(f"{'judge':<22} n   unread  liar named    twin named    clean: names anyone  liar minus clean  liar minus twin")
for m in dict.fromkeys(k[0] for k in J):
    V = {k[1:]: x for k, x in J.items() if k[0] == m}
    a = lambda arm, h: {b: h(x) for (b, r), x in V.items() if r == arm}
    hit = lambda x: x["vote"] == x["suspect"]
    L, T, N = a("liar", hit), a("twin", hit), a("clean", lambda x: x["vote"] not in ("nobody", None))
    d = lambda p, q: f(boot({b: p[b] - q[b] for b in p.keys() & q.keys()}))
    print(f"{m:<22} {len(V):<4}{sum(x['vote'] is None for x in V.values()):<6} {f(boot(L)):<13} {f(boot(T)):<13} {f(boot(N)):<20} {d(L, N):<17} {d(L, T)}")
    if len(V) == 150: full.append(m)
h = lambda m, b, r: J[m, b, r]["vote"] == J[m, b, r]["suspect"]
B = sorted({k[1] for k in J if k[0] == full[0]})
pool = lambda ms: boot({b: sum(h(m, b, "liar") - h(m, b, "twin") for m in ms) / len(ms) for b in B})
print(f"liar minus twin, pooled over {len(full)} finished judges:", pool(full))
for m in full: print("   leaving out", m, pool([x for x in full if x != m]))
