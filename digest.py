"""Render the daily digest the agent files as a GitHub issue."""
from datetime import date


def render(verdicts: list[dict], today: date | None = None) -> str:
    today = today or date.today()
    lines = [f"# Garapan66 digest {today.isoformat()}", "",
             "Deterministic EV gate. Hard rules: **no fee, no card, no mainnet**.",
             "Rejecting traps is a feature.", ""]
    for v in verdicts:
        lines.append(f"- **{v['verdict']}** {v['name']} "
                     f"(score {v['score']}): {'; '.join(v['reasons'])}")
    lines += ["", "_Filed from a Fly.io Sprite through a Sprites connector; "
              "no token lives on the Sprite._"]
    return "\n".join(lines) + "\n"
