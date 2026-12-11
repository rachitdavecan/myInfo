"""Generate the Higgsfield (Kling 2.5 Turbo Pro) clips listed in shots.json.

usage: python generate.py OUTDIR [ids...]
Submits each shot that has no OUTDIR/<id>.mp4 yet (one at a time, 5 s each), polls until it finishes and
downloads it. Stops at the first "not_enough_credits". Auth header is injected by the session's network proxy.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.higgsfield.ai"
HERE = os.path.dirname(os.path.abspath(__file__))
AUTH = {"Authorization": "Key proxy:injected", "Content-Type": "application/json"}


def req(url, body=None):
    r = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=AUTH,
                               method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return json.loads(f.read())
    except urllib.error.HTTPError as e:
        return {"status": "http_error", "code": e.code, "detail": e.read().decode()[:300]}


def main():
    S = json.load(open(os.path.join(HERE, "shots.json")))
    out = sys.argv[1]
    only = set(sys.argv[2:])
    os.makedirs(out, exist_ok=True)
    for shot in S["shots"]:
        sid = shot["id"]
        if shot.get("reuse") or (only and sid not in only):
            continue
        dst = os.path.join(out, f"{sid}.mp4")
        if os.path.exists(dst):
            print(sid, "exists", flush=True)
            continue
        prompt = shot["prompt"].format(shiva=S["shiva"], parvati=S["parvati"]) + ". " + S["style"]
        body = {"prompt": prompt[:2400], "duration": 5, "cfg_scale": 0.5, "negative_prompt": S["negative"]}
        r = req(f"{API}/{S['model']}", body)
        if "request_id" not in r:
            print(sid, "SUBMIT FAILED", r, flush=True)
            if "not_enough_credits" in json.dumps(r):
                break
            continue
        print(sid, "queued", r["request_id"], flush=True)
        for _ in range(120):
            time.sleep(10)
            st = req(r["status_url"])
            if st.get("status") not in ("queued", "in_progress", "http_error"):
                break
        if st.get("status") == "completed" and st.get("video"):
            urllib.request.urlretrieve(st["video"]["url"], dst)
            print(sid, "DONE", flush=True)
        else:
            print(sid, "FAILED", st, flush=True)


if __name__ == "__main__":
    main()
