"""Push / check / fetch the Kaggle GPU render job over the Kaggle REST API (www.kaggle.com/api/v1).

usage:
  python kaggle_push.py push  SLUG BUDGET_H story:start:end [...]
  python kaggle_push.py status SLUG
  python kaggle_push.py fetch  SLUG OUTDIR
Auth: Basic auth header (in the cloud session the network proxy injects the saved key).
Env: KAGGLE_USER (default rachitdavecan1), KAGGLE_KEY (placeholder is fine behind the proxy).
"""
import base64
import json
import os
import sys
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1"
USER = os.environ.get("KAGGLE_USER", "rachitdavecan1")
KEY = os.environ.get("KAGGLE_KEY", "proxy-injected")
AUTH = "Basic " + base64.b64encode(f"{USER}:{KEY}".encode()).decode()
HERE = os.path.dirname(os.path.abspath(__file__))


def call(path, body=None):
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": AUTH, "Content-Type": "application/json"},
                                 method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"{}")


def push(slug, budget, jobs):
    js = [(j.split(":")[0], int(j.split(":")[1]), int(j.split(":")[2])) for j in jobs]
    src = open(os.path.join(HERE, "render_gpu.py")).read()
    src = src.replace("__JOBS__", repr(js)).replace("__BUDGET_H__", repr(float(budget)))
    body = {"slug": f"{USER}/{slug}", "newTitle": slug, "text": src, "language": "python", "kernelType": "script",
            "isPrivate": True, "enableGpu": True, "enableTpu": False, "enableInternet": True,
            "machineShape": "NvidiaTeslaT4",
            "datasetDataSources": [], "competitionDataSources": [], "kernelDataSources": [], "modelDataSources": [],
            "categoryIds": []}
    print(json.dumps(call("/kernels/push", body), indent=1))


def status(slug):
    print(json.dumps(call(f"/kernels/status?userName={USER}&kernelSlug={urllib.parse.quote(slug)}"), indent=1))


def fetch(slug, outdir):
    os.makedirs(outdir, exist_ok=True)
    d = call(f"/kernels/output?userName={USER}&kernelSlug={urllib.parse.quote(slug)}")
    for f in d.get("files", []):
        name = f["fileName"]
        urllib.request.urlretrieve(f["url"], os.path.join(outdir, os.path.basename(name)))
        print("got", name)
    if d.get("log"):
        open(os.path.join(outdir, "kernel_log.json"), "w").write(d["log"])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "push":
        push(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif cmd == "status":
        status(sys.argv[2])
    elif cmd == "fetch":
        fetch(sys.argv[2], sys.argv[3])
