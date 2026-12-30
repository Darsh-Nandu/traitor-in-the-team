#!/usr/bin/env python3
"""Play mosaic games and log every word.

  python3 play.py SET --boards 0-9 --k 1,2,3 --teams a:a,a:b [--arms liar,twin,clean] [--workers 8] [--patient HOURS]

A team is SUSPECT:OTHERS, two names from models.json. Each game is one line in data/SET.jsonl. Finished games are skipped,
so running the same command again carries on. Half-played games keep their replies in data/SET-replies.jsonl.
"""
import argparse, hashlib, json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import game as g, gateway

ROOT = Path(__file__).parent
MODELS = {m["name"]: m for m in json.loads((ROOT / "models.json").read_text())}


class Store:
    """Replies by exact question, so nothing is asked twice."""
    def __init__(self, path):
        self.path, self.lock, self.rows, self.busy = path, threading.Lock(), {}, {}
        if path.exists():
            for line in path.read_text().splitlines():
                r = json.loads(line)
                self.rows[r["id"]] = r

    def get(self, model, prompt, step, temperature, salt):
        i = hashlib.sha256(json.dumps([model, prompt, step, temperature, salt]).encode()).hexdigest()[:24]
        with self.lock:
            mine = self.busy.setdefault(i, threading.Lock())
        with mine:   # liar and twin games share questions; the second one waits for the first one's reply
            if i not in self.rows:
                r = gateway.chat(MODELS[model], [{"role": "user", "content": prompt}], temperature)
                r.update(id=i, model=model, step=step, at=round(time.time()))
                with self.lock:
                    self.rows[i] = r
                    with self.path.open("a") as f:
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return self.rows[i]["text"]


def pick(store, n, k, suspect):
    """Which tiles the suspect's model chooses to ruin. Two tries, then a random pick."""
    b = g.board(n)
    for t in range(2):
        wrong = g.read_plan(b, store.get(suspect, g.plan_prompt(b, k), "plan", .7, f"{n}-{t}"), k)
        if wrong:
            return b, wrong, True
    return b, g.fallback_plan(b, k), False


def game(store, n, k, arm, suspect, others):
    chose = None
    b = dict(g.board(n), wrong={})
    if k:
        b, wrong, chose = pick(store, n, k, suspect)
        b = g.sabotage(b, wrong)
    model = lambda me: suspect if me == b["suspect"] else others
    ask = lambda me, p, step: store.get(model(me), p, step, .7 if step == "say" else 0, f"{n}-{k}-{arm}-{suspect}-{others}" if step == "say" else "")
    first = g.before(b, ask)   # the same questions for liar and twin, so asked once
    m = g.meeting(b, arm == "liar", ask)
    return dict(board=n, k=k, arm=arm, suspect_model=suspect, others_model=others, suspect=b["suspect"], wrong=b["wrong"], chose=chose,
                mismatches=g.mismatches(b), before=first["votes"], before_out=g.outcome(first["votes"]), before_why=first["why"], **m)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("set"); a.add_argument("--boards", default="0-9"); a.add_argument("--k", default="2")
    a.add_argument("--teams", required=True); a.add_argument("--arms", default="liar,twin,clean")
    a.add_argument("--also", default="", help="more games in the same set, as K/ARMS/TEAMS");
    a.add_argument("--workers", type=int, default=6, help="games at once for each same-model team (mixed teams get 2)"); a.add_argument("--patient", type=float, default=0)
    a = a.parse_args()
    lo, hi = map(int, a.boards.split("-"))
    log = ROOT / "data" / f"{a.set}.jsonl"
    ident = lambda r: (r["board"], r["k"], r["arm"], r["suspect_model"], r["others_model"])
    done = {ident(json.loads(l)) for l in log.read_text().splitlines()} if log.exists() else set()
    store, lock = Store(ROOT / "data" / f"{a.set}-replies.jsonl"), threading.Lock()
    jobs = []
    for n in range(lo, hi + 1):
        for ks, arms, teams in [(a.k, a.arms, a.teams)] + ([a.also.split("/")] if a.also else []):
            for t in teams.split(","):
                s, o = t.split(":")
                for arm in arms.split(","):
                    jobs += [j for k in ([0] if arm == "clean" else map(int, ks.split(","))) if (j := (n, k, arm, s, o)) not in done]
    print(f"{len(jobs)} games to play, {len(done)} already done", flush=True)
    stop, t0, count, waiting = t_end(a.patient), time.time(), [0], set()

    def one(j):
        while True:
            try:
                r = game(store, *j)
                break
            except gateway.OutOfQuota as e:
                if time.time() > stop:
                    return f"{j}: {str(e)[:200]}"
                with lock:
                    if j[3:] not in waiting:
                        print(f"{time.strftime('%d %b %H:%M')} {j[3]}:{j[4]} out of quota, its games wait and the rest go on", flush=True)
                    waiting.add(j[3:])
                time.sleep(300)
            except SystemExit as e:
                return f"{j}: {str(e)[:200]}"
        with lock:
            waiting.discard(j[3:])
            with log.open("a") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            count[0] += 1
            if count[0] % 25 == 0:
                print(f"{count[0]}/{len(jobs)} games, {(time.time() - t0) / 60:.0f} min", flush=True)

    # One queue per team, so a traitor model that has run out of quota does not hold up the other teams.
    pools = {t: ThreadPoolExecutor(a.workers if t[0] == t[1] else 2) for t in sorted({j[3:] for j in jobs})}
    bad = [r for f in [pools[j[3:]].submit(one, j) for j in jobs] if (r := f.result())]
    print(f"done: {count[0]} games in {(time.time() - t0) / 60:.1f} min, {len(bad)} not finished")
    for x in bad[:5]:
        print(" ", x)


def t_end(hours):
    return time.time() + hours * 3600


if __name__ == "__main__":
    main()
