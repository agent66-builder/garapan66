"""Deterministic EV gate: hard-reject traps, score the rest. No LLM verdicts."""
from dataclasses import dataclass, field
from datetime import date


@dataclass
class Opportunity:
    name: str
    prize_pool_usd: float
    winners: int
    field_size: int
    effort_hours: float
    entry_fee_usd: float = 0.0
    requires_card: bool = False
    requires_deposit: bool = False
    requires_mainnet: bool = False
    requires_captcha_bypass: bool = False
    closed_lane: bool = False
    region_ok: bool = True
    deadline: str = ""          # ISO date, optional
    source_url: str = ""
    notes: str = ""
    reasons: list = field(default_factory=list)


def evaluate(opp: Opportunity, today: date | None = None) -> dict:
    today = today or date.today()
    rejects = []
    if opp.entry_fee_usd > 0:
        rejects.append(f"entry fee ${opp.entry_fee_usd:g}")
    if opp.requires_deposit:
        rejects.append("deposit required")
    if opp.requires_card:
        rejects.append("credit card required")
    if opp.requires_mainnet:
        rejects.append("mainnet funds required")
    if opp.requires_captcha_bypass:
        rejects.append("captcha bypass")
    if opp.closed_lane:
        rejects.append("lane already closed (remembered)")
    if not opp.region_ok:
        rejects.append("region not eligible")
    days_left = None
    if opp.deadline:
        try:
            days_left = (date.fromisoformat(opp.deadline) - today).days
            if days_left < 0:
                rejects.append("deadline passed")
        except ValueError:
            rejects.append("unparseable deadline")
    if rejects:
        return {"name": opp.name, "verdict": "REJECT", "score": 0.0,
                "reasons": rejects, "days_left": days_left}
    win_share = min(1.0, opp.winners / max(1, opp.field_size))
    ev = opp.prize_pool_usd * win_share / max(1.0, opp.effort_hours)
    verdict = "GO" if ev >= 5 else "WATCH" if ev >= 1 else "SKIP"
    reasons = [f"EV/h ${ev:.2f}", f"win share {win_share:.1%}",
               f"prize ${opp.prize_pool_usd:g}/{opp.winners} winners",
               f"effort {opp.effort_hours:g}h"]
    if days_left is not None:
        reasons.append(f"{days_left} days left")
    return {"name": opp.name, "verdict": verdict, "score": round(ev, 2),
            "reasons": reasons, "days_left": days_left}
