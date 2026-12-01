"""Push this folder to the private token from .env and trigger the render workflow.
Never prints the token."""
import os, subprocess, sys, urllib.request, json

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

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
branch = env.get("GITHUB_BRANCH", "main")
if not token or not owner or not repo:
    sys.exit("Fill GITHUB_TOKEN, GITHUB_REPO_OWNER and GITHUB_REPO_NAME in .env first.")

def run(args, check=True):
    print("+", " ".join(a if "x-access-token" not in a else "<auth>" for a in args))
    return subprocess.run(args, check=check)

if not os.path.isdir(".git"):
    run(["git", "init", "-b", branch])
run(["git", "add", "-A"])
run(["git", "-c", "user.name=OpenCode Render", "-c", "user.email=render@local",
     "commit", "-m", "Dyatlov short render pipeline"], check=False)

url = f"https://x-access-token:{token}@github.com/{owner}/{repo}.git"
p = subprocess.run(["git", "push", "-u", url, branch], capture_output=True, text=True)
if p.returncode != 0:
    print("normal push failed; retrying with force")
    p = subprocess.run(["git", "push", "-f", "-u", url, branch], capture_output=True, text=True)
if p.returncode != 0:
    sys.exit("git push failed:\n" + p.stderr.replace(token, "<TOKEN>"))
print("push OK")

body = json.dumps({"ref": branch}).encode()
req = urllib.request.Request(
    f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/render.yml/dispatches",
    data=body,
    headers={"Authorization": f"Bearer {token}",
             "Accept": "application/vnd.github+json",
             "Content-Type": "application/json"},
    method="POST")
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("workflow dispatched, HTTP", r.status)
except Exception as e:
    sys.exit("workflow dispatch failed: " + str(e))
print("Now run: python github_fetch.py   (or watch the Actions tab)")
