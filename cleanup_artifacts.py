"""Delete expired artifacts and old workflow runs from this repository.

Usage: python cleanup_artifacts.py --artifact-days 3 --run-days 14
Uses GH_TOKEN (GitHub Actions built-in token) and GITHUB_REPOSITORY.
"""
import os, sys, json, argparse, datetime, urllib.request, urllib.error

p = argparse.ArgumentParser()
p.add_argument("--artifact-days", type=int, default=3)
p.add_argument("--run-days", type=int, default=14)
args = p.parse_args()

token = os.environ.get("GH_TOKEN", "")
repo = os.environ.get("GITHUB_REPOSITORY", "")
if not token or not repo:
    sys.exit("GH_TOKEN and GITHUB_REPOSITORY are required")
H = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
API = f"https://api.github.com/repos/{repo}"
now = datetime.datetime.now(datetime.timezone.utc)

def get(url):
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def delete(url):
    req = urllib.request.Request(url, headers=H, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code

# artifacts — paginate
artifacts = []
page = 1
while True:
    batch = get(f"{API}/actions/artifacts?per_page=100&page={page}")
    artifacts += batch.get("artifacts", [])
    if len(batch.get("artifacts", [])) < 100:
        break
    page += 1

for a in artifacts:
    created = datetime.datetime.fromisoformat(a["created_at"].replace("Z", "+00:00"))
    age = (now - created).days
    if age >= args.artifact_days:
        print("delete artifact", a["name"], age, "days", delete(f"{API}/actions/artifacts/{a['id']}"))

# workflow runs — paginate
runs = []
page = 1
while True:
    batch = get(f"{API}/actions/runs?per_page=100&page={page}")
    runs += batch.get("workflow_runs", [])
    if len(batch.get("workflow_runs", [])) < 100:
        break
    page += 1

for r in runs:
    created = datetime.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
    age = (now - created).days
    if age >= args.run_days:
        print("delete run", r["id"], age, "days", delete(f"{API}/actions/runs/{r['id']}"))

print("cleanup done: artifacts>=", args.artifact_days, "d, runs>=", args.run_days, "d")
