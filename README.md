# 🎄 Garapan66

Personal opportunity-hunting agent living on a **Fly.io Sprite** (Hack-mas 2026).
It remembers closed lanes, scores opportunities with a **deterministic EV gate**,
and **REJECTS traps out loud**: entry fees, credit cards, deposits, mainnet
funds, captcha bypass, dead deadlines, ineligible regions.

Daily digest → GitHub issue through a **Sprites connector**, so no token ever
lives on the Sprite. The UI is an intentionally tacky Christmas sweater;
the decisions are serious.

## Run

```sh
python3 agent.py init      # seed memory (SQLite on the Sprite disk)
python3 agent.py list      # verdicts with reasons
python3 agent.py digest    # Markdown digest
python3 agent.py report    # file digest as GitHub issue via connector
python3 agent.py publish   # upload source to this repo via connector
python3 agent.py serve     # sweater UI on :8080
python3 -m unittest discover tests
```

Stdlib Python only. No process runs 24/7: the Sprite wakes on HTTP/exec,
works, and sleeps again — that is how a $1 credit lasts the whole event.
Spend limit on the Sprite: $0.95/month. No card, no top-up.

## Architecture

- `ev_gate.py` — hard-reject + EV/hour scoring, human-readable reasons.
- `memory.py` — SQLite persistent memory: profile, lanes, verdict audit
  trail, digests. Closed/trap lanes stay rejected across sleep/restart.
- `connector.py` — discovers the GitHub connector via
  `sprite-env connectors find github`, calls the gateway with **no
  Authorization header**; the credential never enters the Sprite.
- `digest.py` — Markdown digest (GO → WATCH → SKIP → REJECT).
- `ui.py` — sweater UI + evaluate form + `/digest` + `/api/lanes`.
- `agent.py` — CLI tying it together.

Built during Fly.io Hack-mas (26 Dec 2026 – 1 Jan 2027) inside the Sprite.
