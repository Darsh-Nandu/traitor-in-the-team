"""Calls to the FreeLLMAPI gateway, taken from Experiment 1 (Peer Pressure Test)."""
import json, os, re, sys, threading, time, urllib.error, urllib.request, uuid
from pathlib import Path

BASE = os.environ.get("FREELLMAPI_URL", "http://127.0.0.1:3001/v1")
PER_MINUTE = float(os.environ.get("TRAITOR_PER_MINUTE", 90))  # the gateway allows 120 in total
# The second one is the first experiment's folder, if it sits next to this one.
ENV_FILES = [Path(__file__).parent / ".env", Path(__file__).parent.parent / "Peer Pressure Test" / ".env"]


class OutOfQuota(Exception):
    pass


def key():
    k = os.environ.get("FREELLMAPI_KEY")
    for env in ENV_FILES:
        if not k and env.exists():
            for line in env.read_text().splitlines():
                if line.strip().startswith("FREELLMAPI_KEY="):
                    k = line.split("=", 1)[1].strip().strip("\"'")
    if not k:
        sys.exit("No gateway key. Put FREELLMAPI_KEY=... in the .env file in this folder.")
    return k


_slot, _next, _lanes = threading.Lock(), {}, {}
ERRORS = Path(__file__).parent / "data" / "gateway-errors.log"


def lane(name, size):
    """At most `size` calls to one model at a time."""
    with _slot:
        return _lanes.setdefault(name, threading.Semaphore(size))


def hold(name, seconds, why):
    """After a refusal, keep every worker off this model for a while instead of knocking again."""
    with _slot:
        _next[name] = max(_next.get(name, 0), time.time() + seconds)
    with ERRORS.open("a") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {name} hold {seconds:.0f}s {why[:260]!r}\n")


def throttle(model):
    """Space calls for each model, and for all models that share a provider ("pool"), and overall."""
    me, pool, now = model["id"], model.get("pool", model["id"]), time.time()
    with _slot:
        at = max(now, *(_next.get(k, 0) for k in ("all", me, "pool " + pool)))
        _next[me] = at + model.get("gap", 6)
        _next["pool " + pool] = max(now, _next.get("pool " + pool, 0)) + model.get("pool_gap", 0)
        _next["all"] = max(now, _next.get("all", 0)) + 60 / PER_MINUTE
    time.sleep(max(0, at - time.time()))


def http(path, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body else None, headers={
        "Authorization": f"Bearer {key()}", "Content-Type": "application/json",
        "X-FreeLLM-Cache": "off", "X-FreeLLM-Compress": "off",
        # Without this the gateway keeps a conversation on whichever provider last answered it, so a wrong route sticks.
        "X-Session-Id": uuid.uuid4().hex})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r), r.headers


def retry_wait(header, text):
    """Seconds the gateway asks us to wait, from the header or its error body. 0 if it does not say."""
    if (header or "").isdigit():
        return float(header)
    m = re.search(r"Retry in (\d+)s", text)
    if m:
        return float(m.group(1)) + 1
    m = re.search(r'"retryAtMs":\s*(\d+)', text)
    return max(0.0, int(m.group(1)) / 1000 - time.time() + 1) if m else 0.0


def chat(model, messages, temperature, tries=8):
    """One reply from exactly the model asked for. Replies from any other model are discarded."""
    body = dict(model=model["id"], messages=messages, temperature=temperature,
                max_tokens=model.get("max_tokens", 1500), **model.get("extra", {}))
    swapped, last = [], ""
    for attempt in range(tries):
        try:
            with lane(model["id"], model.get("lanes", 2)):
                throttle(model)
                data, head = http("/chat/completions", body)
        except urllib.error.HTTPError as e:
            last = f"{e.code} {e.read()[:2000].decode(errors='replace')}"
            # These two appear when the good route is only cooling down and a worse one was tried instead.
            passing = "Every routed provider" in last or "provider_rejected_request" in last
            if e.code in (400, 401, 402, 403, 404, 422) and not passing:
                raise SystemExit(f"{model['id']}: {last}")
            wait = retry_wait(e.headers.get("Retry-After"), last)
            if wait > 900:
                raise OutOfQuota(f"{model['id']}: gateway asks to wait {wait:.0f}s. {last}")
            hold(model["id"], wait or min(60, 4 * 2 ** attempt), last)
            continue
        except (OSError, ValueError) as e:
            last = repr(e)
            hold(model["id"], min(60, 4 * 2 ** attempt), last)
            continue
        served = head.get("X-Routed-Via", "")
        if model.get("served") and served not in model["served"]:
            swapped.append(served)
            last = f"served by {served!r}"
            hold(model["id"], min(90, 20 * 2 ** attempt), last)  # the right provider is cooling down, usually for about 80s
            continue
        choice = data["choices"][0]
        return dict(text=(choice["message"].get("content") or "").strip(), served=served,
                    finish=choice.get("finish_reason"), usage=data.get("usage"), swapped=swapped)
    raise OutOfQuota(f"{model['id']}: gave up after {tries} tries. Last problem: {last}")
