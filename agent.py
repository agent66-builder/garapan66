#!/usr/bin/env python3
"""Garapan66 — personal opportunity agent on a Fly.io Sprite.

Commands: init | list | digest | report | publish | serve
report/publish talk to GitHub only through the Sprites connector gateway.
"""
import argparse
import base64
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connector
import digest as digest_mod
import memory

REPO = "agent66-builder/garapan66"
HERE = os.path.dirname(os.path.abspath(__file__))


def cmd_init(_):
    for v in memory.init_seed():
        print(v["verdict"], v["name"], v["score"], "; ".join(v["reasons"]))


def cmd_list(_):
    for v in memory.all_verdicts():
        print(v["verdict"], v["name"], v["score"], "; ".join(v["reasons"]))


def cmd_digest(_):
    print(digest_mod.render(memory.all_verdicts()))


def ensure_repo() -> tuple[int, dict]:
    status, repo = connector.call(f"/repos/{REPO}")
    if status == 200:
        return status, repo
    return connector.call("/user/repos", "POST", {
        "name": "garapan66", "private": False,
        "description": "Garapan66: Sprite agent with deterministic EV gate that "
                       "rejects fee/card/mainnet traps. Fly.io Hack-mas 2026.",
        "auto_init": False})


def cmd_report(_):
    status, repo = ensure_repo()
    print("repo", status, repo.get("html_url", repo.get("message")))
    md = digest_mod.render(memory.all_verdicts())
    status, issue = connector.call(f"/repos/{REPO}/issues", "POST", {
        "title": f"Garapan66 digest {date.today().isoformat()}", "body": md})
    print("issue", status, issue.get("html_url", issue.get("message")))
    if status in (200, 201):
        memory.save_digest(md, issue["html_url"])


def cmd_publish(_):
    """Upload source files to the repo via the connector (contents API)."""
    status, repo = ensure_repo()
    print("repo", status, repo.get("html_url", repo.get("message")))
    files = ["agent.py", "ev_gate.py", "memory.py", "connector.py", "digest.py",
             "ui.py", "README.md", "tests/test_garapan66.py"]
    for rel in files:
        path = os.path.join(HERE, rel)
        if not os.path.exists(path):
            print("skip missing", rel); continue
        with open(path, "rb") as f:
            content = base64.b64encode(f.read()).decode()
        status, existing = connector.call(f"/repos/{REPO}/contents/{rel}")
        payload = {"message": f"Garapan66 in-window build: {rel}", "content": content}
        if status == 200 and existing.get("sha"):
            payload["sha"] = existing["sha"]
        status, res = connector.call(f"/repos/{REPO}/contents/{rel}", "PUT", payload)
        commit = (res.get("commit") or {}).get("sha", res.get("message"))
        print(rel, status, commit)


def cmd_serve(args):
    import ui
    ui.serve(args.port)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("init", "list", "digest", "report", "publish"):
        sub.add_parser(name)
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8080)
    args = p.parse_args()
    {"init": cmd_init, "list": cmd_list, "digest": cmd_digest,
     "report": cmd_report, "publish": cmd_publish, "serve": cmd_serve}[args.cmd](args)
