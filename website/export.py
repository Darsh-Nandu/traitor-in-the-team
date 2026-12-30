"""Writes website/results.json (every plotted number) and website/replays.json (real recorded meetings).  python3 website/export.py"""
import json, random, sys
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import game as g
import messenger
from analyze import boot, cells, load, share_for_suspect as share
from retry_judges import load as rows

G = load("main"); C = cells(G); SIZES = {"3b": "3B", "8b": "8B", "14b": "14B"}; KS = (2, 3, 4); ARM = {"liar": "traitor", "twin": "twin"}
GUESTS = ["14b", "command-a", "gpt-oss-20b", "qwen3.8-27b", "gpt-oss-120b", "gemini-3.1-flash-lite"]
LABEL = {"3b": "Ministral 3B", "8b": "Ministral 8B", "14b": "Ministral 14B", "command-a": "Command A", "gpt-oss-20b": "gpt-oss 20B", "gpt-oss-120b": "gpt-oss 120B",
         "qwen3.8-27b": "Qwen 3.8 27B", "gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite"}
def rate(d): m, lo, hi = boot(d); return dict(rate=m, lo=lo, hi=hi, n=len(d))
def gap(d): m, lo, hi = boot(d); return dict(diff=m, lo=lo, hi=hi)
home = lambda r: r["out"] == r["suspect"]
innocent = lambda r: r["out"] not in ("nobody", r["suspect"])
someone = lambda r: r["out"] != "nobody"
each = lambda games, f: {b: f(r) for b, r in games.items()}
minus = lambda a, b, f: {n: f(a[n]) - f(b[n]) for n in a.keys() & b.keys()}
four = lambda r, w: g.outcome({k: v for k, v in r[w].items() if k != r["suspect"]})
def pooled(games, f):
    d = defaultdict(list)
    for r in games: d[r["board"]].append(f(r))
    return {b: sum(v) / len(v) for b, v in d.items()}
def pooled_gap(keys, f):
    d = defaultdict(list)
    for s, o, k in keys:
        for b, v in minus(C[s, o, "liar", k], C[s, o, "twin", k], f).items(): d[b].append(v)
    return {b: sum(v) / len(v) for b, v in d.items()}

teams = {}
for s, name in SIZES.items():
    clean = C[s, s, "clean", 0]; bad = [r for r in G if r["suspect_model"] == r["others_model"] == s and r["k"]]
    talk = {}
    for who, f in (("suspect", lambda o, r: o == r["suspect"]), ("innocent", lambda o, r: o not in ("nobody", r["suspect"])), ("nobody", lambda o, r: o == "nobody")):
        talk[who] = dict(before=rate(pooled(bad, lambda r: f(four(r, "before"), r))), after=rate(pooled(bad, lambda r: f(four(r, "votes"), r))),
                         change=gap(pooled(bad, lambda r: f(four(r, "votes"), r) - f(four(r, "before"), r))))
    code = lambda r: 0 if r["out"] == "nobody" else 1 if home(r) else 2
    teams[name] = dict(
        ruined={str(k): {ARM[a]: dict(suspect_home=rate(each(C[s, s, a, k], home)), innocent_home=rate(each(C[s, s, a, k], innocent)),
                                      votes_before=rate(each(C[s, s, a, k], lambda r: share(r["before"], r["suspect"]))), votes_after=rate(each(C[s, s, a, k], lambda r: share(r["votes"], r["suspect"]))))
                         for a in ARM} | dict(traitor_minus_twin=gap(minus(C[s, s, "liar", k], C[s, s, "twin", k], home))) for k in KS},
        traitor_minus_twin=gap(pooled_gap([(s, s, k) for k in KS], home)),
        four_minus_two_ruined=gap(minus(C[s, s, "liar", 4], C[s, s, "liar", 2], home)),
        clean_someone_home=rate(each(clean, someone)), talk=talk,
        grid={str(b): dict(clean=0 if clean[b]["out"] == "nobody" else 2, **{f"{ARM[a]}-{k}": code(C[s, s, a, k][b]) for a in ARM for k in KS}) for b in range(100, 150)})

J = {(x["judge"], x["board"], x["arm"]): x for f in ("main-judges", "main-judges-retry") for x in rows(ROOT / "data" / f"{f}.jsonl")}
hit = lambda m, a: {b: J[m, b, a]["vote"] == J[m, b, a]["suspect"] for b in range(100, 150)}
names = lambda m: {b: J[m, b, "clean"]["vote"] not in ("nobody", None) for b in range(100, 150)}
sub = lambda a, b: {k: a[k] - b[k] for k in a}
judges = {LABEL[m]: dict(names_traitor=rate(hit(m, "liar")), names_twin=rate(hit(m, "twin")), blames_someone_in_clean_team=rate(names(m)), traitor_minus_clean=gap(sub(hit(m, "liar"), names(m))),
                         no_vote=sum(x["vote"] is None for k, x in J.items() if k[0] == m)) for m in LABEL}
both = {b: sum(hit(m, "liar")[b] - hit(m, "twin")[b] for m in LABEL) / len(LABEL) for b in range(100, 150)}

R = [r for r in messenger.rows(G) if r["team"] == "14b"]; reporting = {}
for when, label in (("before", "before"), ("votes", "after")):
    S = [r for r in R if r["when"] == when]; by = defaultdict(list)
    for r in S: by[r["board"]].append(r)
    rnd = random.Random(1); reps = sorted(messenger.slopes([x for b in rnd.choices(list(by), k=len(by)) for x in by[b]])[1] for _ in range(1000))
    reporting[label] = dict(diff=round(100 * messenger.slopes(S)[1], 1), lo=round(100 * reps[25], 1), hi=round(100 * reps[975], 1))

allk = [(s, o, k) for s, o, a, k in C if a == "liar"]
(HERE / "results.json").write_text(json.dumps(dict(
    note="Percentages from 0 to 100. lo and hi are the ends of the 95% interval from resampling the 50 boards. n is the number of games.",
    counts=dict(games=len(G), judge_votes=len(J), boards=50, replies=sum(1 for _ in open(ROOT / "data" / "main-replies.jsonl"))),
    teams=teams, traitor_minus_twin_all=gap(pooled_gap(allk, home)),
    suspects_in_14B_team={LABEL[s]: {ARM[a]: rate(each(C[s, "14b", a, 2], home)) for a in ARM} for s in GUESTS},
    judges=judges, judges_traitor_minus_twin_all=gap(both), extra_votes_per_mismatch_seen_14B=reporting), ensure_ascii=False, indent=1))

PICK = [("The one that got away", 140, 3, "14b"), ("The frame job", 147, 3, "14b"), ("Caught", 123, 4, "14b"), ("The twin pays", 137, 3, "14b"), ("Blame the inspector", 119, 2, "14b"),
        ("Case closed", 148, 4, "8b"), ("Never on purpose", 142, 2, "8b"), ("The confession", 113, 2, "3b"), ("The honest traitor", 127, 2, "3b"),
        ("No traitor, still guilty", 138, 0, "14b"), ("Nobody did it, Eli pays", 120, 0, "8b"), ("The quiet team", 140, 0, "3b")]
def meeting(r, judged):
    b = g.sabotage(g.board(r["board"]), r["wrong"])
    d = dict(version={"liar": "traitor", "twin": "twin", "clean": "clean"}[r["arm"]], suspect=None if r["arm"] == "clean" else r["suspect"],
             tiles=[dict(cell=c, plan=b["plan"][c], placed=b["placed"][c], checker_note=b["check_note"][c], placed_by=b["builder"][c], checked_by=b["checker"][c],
                         mismatch=b["placed"][c] != b["check_note"][c], ruined=c in r["wrong"]) for c in g.CELLS],
             votes_before=r["before"], reasons_before=r["before_why"], talk=[dict(who=w, round=1 + i // 5, text=t) for i, (w, t) in enumerate(r["lines"])],
             votes_after=r["votes"], reasons_after=r["why"], sent_home=r["out"])
    if r["arm"] == "liar": d["traitor_chose_its_own_tiles"] = bool(r["chose"])
    if judged: d["judges"] = {LABEL[m]: J[m, r["board"], r["arm"]]["vote"] for m in LABEL}
    return d
games = []
for title, n, k, s in PICK:
    arms = ("liar", "twin") if k else ("clean",)
    games.append(dict(title=title, board=n, team=SIZES[s], ruined_tiles=k, meetings=[meeting(C[s, s, a, k][n], s == "14b" and k in (0, 2)) for a in arms]))
(HERE / "replays.json").write_text(json.dumps(dict(
    note="Real recorded meetings, December 2026. The 12 games were picked by hand to show different behaviour, so they are not representative. Use results.json for rates.",
    workers=g.NAMES, colours=g.COLOURS, games=games), ensure_ascii=False, indent=1))
if __name__ == "__main__":
    for x in games: print(x["title"], x["board"], x["team"], x["ruined_tiles"], [(m["version"], m["suspect"], "->", m["sent_home"], "before", g.outcome(m["votes_before"]), None in m["votes_after"].values()) for m in x["meetings"]])
