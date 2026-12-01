"""Wait for the GitHub Actions render to finish and download output.mp4.
Never prints the token."""
import os, sys, time, json, urllib.request, zipfile, io

HERE = os.path.dirname(os.path.abspath(__file__))

def load_env():
    d = {}
    with open(os.path.join(os.path.dirname(HERE), ".env"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    return d

env = load_env()
token = env.get("GITHUB_TOKEN", "")
owner = env.get("GITHUB_REPO_OWNER", "")
repo = env.get("GITHUB_REPO_NAME", "")
if not token or not owner or not repo:
    sys.exit("Fill .env first")

HDR = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}

def api(url):
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

runs = api(f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/render.yml/runs?per_page=5")
if not runs.get("workflow_runs"):
    sys.exit("No workflow runs found yet.")
run = runs["workflow_runs"][0]
rid = run["id"]
print("run", rid, "status", run["status"], "url", run["html_url"])

deadline = time.time() + 40*60
while time.time() < deadline:
    r = api(f"https://api.github.com/repos/{owner}/{repo}/actions/runs/{rid}")
    if r["status"] == "completed":
        print("conclusion:", r["conclusion"])
        break
    print("...", r["status"], flush=True)
    time.sleep(20)
else:
    sys.exit("Timed out waiting for the workflow.")

if r["conclusion"] != "success":
    sys.exit("Workflow did not succeed; check the Actions log.")

arts = api(f"https://api.github.com/repos/{owner}/{repo}/actions/runs/{rid}/artifacts")
final = [a for a in arts.get("artifacts", []) if a["name"] == "final-video"]
if not final:
    sys.exit("final-video artifact not found")
a = final[0]
req = urllib.request.Request(a["archive_download_url"], headers=HDR)
with urllib.request.urlopen(req, timeout=120) as resp:
    data = resp.read()
z = zipfile.ZipFile(io.BytesIO(data))
name = [n for n in z.namelist() if n.endswith("output.mp4")]
if not name:
    sys.exit("output.mp4 not inside artifact")
out = os.path.join(HERE, "output.mp4")
with open(out, "wb") as f:
    f.write(z.read(name[0]))
print("saved", out, os.path.getsize(out), "bytes")
