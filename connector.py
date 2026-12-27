"""Sprites connector gateway client. No token ever enters the Sprite.

Discovery: `sprite-env connectors find github` prints the connected
connector with a gateway_base_url. Calls go to that base with NO
Authorization header; the gateway attaches the credential outside the Sprite.
"""
import json
import os
import subprocess
import urllib.error
import urllib.request

_cache = {}


def gateway_base(provider: str = "github") -> str:
    if provider in _cache:
        return _cache[provider]
    env = os.environ.get("GARAPAN66_GATEWAY_BASE")
    if env:
        _cache[provider] = env.rstrip("/")
        return _cache[provider]
    out = subprocess.run(["sprite-env", "connectors", "find", provider],
                         capture_output=True, text=True, timeout=30)
    data = json.loads(out.stdout)
    if data.get("match") != "connected":
        raise RuntimeError(f"connector {provider} not connected: {data.get('match')}")
    base = data["connector"]["gateway_base_url"].rstrip("/")
    _cache[provider] = base
    return base


def call(path: str, method: str = "GET", payload: dict | None = None,
         provider: str = "github") -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        gateway_base(provider) + "/" + path.lstrip("/"), data=data, method=method,
        headers={"Content-Type": "application/json",
                 "Accept": "application/vnd.github+json"})  # no Authorization
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except json.JSONDecodeError:
            return e.code, {"raw": raw[:500]}
