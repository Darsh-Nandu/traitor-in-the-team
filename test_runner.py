"""A model that is out of quota must not hold up any other model, in play.py or judge.py. No network."""
import json, shutil, sys, tempfile, threading, time
from pathlib import Path
import gateway, judge, play

tmp = Path(tempfile.mkdtemp()); (tmp / "data").mkdir()
play.ROOT = judge.ROOT = tmp
NAP, real = 0.02, time.sleep
time.sleep = lambda s: real(min(s, NAP))
BLOCKED, blocked = {"command-a", "gemini-3.1-flash-lite"}, threading.Event()
blocked.set()


def fake(store, n, k, arm, s, o):
    if s in BLOCKED and blocked.is_set():
        raise gateway.OutOfQuota("daily limit")
    return dict(board=n, k=k, arm=arm, suspect_model=s, others_model=o, suspect="Ada")


def chat(model, messages, temperature):
    if model["id"] in BLOCKED and blocked.is_set():
        raise gateway.OutOfQuota("daily limit")
    return dict(text="VOTE: nobody", served="x")


def run(main, argv, log, key, free, total):
    sys.argv = argv; blocked.set()
    t = threading.Thread(target=main); t.start()
    count = lambda: [json.loads(l)[key] for l in log.read_text().splitlines()] if log.exists() else []
    end = time.time() + 15
    while len(count()) < free and time.time() < end:
        real(0.05)
    seen = count()
    assert len(seen) == free and not BLOCKED & set(seen), f"others held up: {len(seen)} of {free}"
    blocked.clear(); t.join(15)
    assert not t.is_alive() and len(count()) == total, f"{len(count())} of {total}"


play.game = fake; gateway.chat = chat; judge.prompt = lambda r: "x"
G = "gemini-3.1-flash-lite:14b,command-a:14b,qwen3.8-27b:14b,gpt-oss-120b:14b,gpt-oss-20b:14b"
run(play.main, ["play", "main", "--boards", "100-109", "--k", "2,3,4", "--teams", "3b:3b,8b:8b,14b:14b", "--also", "2/liar,twin/" + G, "--patient", "1"],
    tmp / "data/main.jsonl", "suspect_model", 270, 310)
run(judge.main, ["judge", "main", "out", "--boards", "100-109", "--team", "14b:14b", "--k", "2", "--judges", "3b,8b,14b,gemini-3.1-flash-lite,command-a,qwen3.8-27b,gpt-oss-120b,gpt-oss-20b", "--patient", "1"],
    tmp / "data/out.jsonl", "judge", 180, 240)
shutil.rmtree(tmp)
print("RUNNER CHECKS PASSED")
