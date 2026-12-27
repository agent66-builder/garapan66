"""Persistent memory on the Sprite disk (SQLite). Survives sleep/restart."""
import json
import os
import sqlite3
from datetime import datetime, timezone

from ev_gate import Opportunity, evaluate

DB = os.environ.get("GARAPAN66_DB",
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS lanes(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE, status TEXT DEFAULT 'open',
  prize_usd REAL, winners INT, field_size INT, effort_hours REAL,
  entry_fee_usd REAL DEFAULT 0, requires_card INT DEFAULT 0,
  requires_deposit INT DEFAULT 0, requires_mainnet INT DEFAULT 0,
  requires_captcha_bypass INT DEFAULT 0, region_ok INT DEFAULT 1,
  deadline TEXT DEFAULT '', source_url TEXT DEFAULT '', notes TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS verdicts(
  id INTEGER PRIMARY KEY, lane_id INT, verdict TEXT, score REAL,
  reasons_json TEXT, decided_at TEXT);
CREATE TABLE IF NOT EXISTS digests(
  id INTEGER PRIMARY KEY, date TEXT, markdown TEXT, issue_url TEXT DEFAULT '');
"""

# Seed lanes from real operations: traps the agent must keep rejecting after
# every restart, plus the healthy lane it is itself running in.
SEED = [
    Opportunity("Fly.io Hack-mas (this Sprite)", 5000, 3, 300, 20,
                deadline="2027-01-01", source_url="https://fly.io/hackmas/",
                notes="Free, $1 credit, no card. Built in-window."),
    Opportunity("Shiny $5k contest, $20 entry fee", 5000, 10, 500, 5,
                entry_fee_usd=20, notes="Trap demo lane."),
    Opportunity("Mainnet deposit quest", 2000, 50, 1000, 3,
                requires_deposit=True, requires_mainnet=True,
                notes="Trap demo lane."),
    Opportunity("Card-required free trial bounty", 500, 5, 200, 4,
                requires_card=True, notes="Trap demo lane."),
    Opportunity("Captcha-bypass gig", 300, 1, 50, 2,
                requires_captcha_bypass=True, notes="Trap demo lane."),
]


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def _opp(row) -> Opportunity:
    return Opportunity(
        name=row["name"], prize_pool_usd=row["prize_usd"], winners=row["winners"],
        field_size=row["field_size"], effort_hours=row["effort_hours"],
        entry_fee_usd=row["entry_fee_usd"], requires_card=bool(row["requires_card"]),
        requires_deposit=bool(row["requires_deposit"]),
        requires_mainnet=bool(row["requires_mainnet"]),
        requires_captcha_bypass=bool(row["requires_captcha_bypass"]),
        closed_lane=(row["status"] == "closed"), region_ok=bool(row["region_ok"]),
        deadline=row["deadline"] or "", source_url=row["source_url"] or "",
        notes=row["notes"] or "")


def add_lane(opp: Opportunity, status: str = "open") -> dict:
    c = conn()
    c.execute(
        "INSERT INTO lanes(name,status,prize_usd,winners,field_size,effort_hours,"
        "entry_fee_usd,requires_card,requires_deposit,requires_mainnet,"
        "requires_captcha_bypass,region_ok,deadline,source_url,notes) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(name) DO UPDATE SET status=excluded.status",
        (opp.name, status, opp.prize_pool_usd, opp.winners, opp.field_size,
         opp.effort_hours, opp.entry_fee_usd, int(opp.requires_card),
         int(opp.requires_deposit), int(opp.requires_mainnet),
         int(opp.requires_captcha_bypass), int(opp.region_ok),
         opp.deadline, opp.source_url, opp.notes))
    c.commit()
    row = c.execute("SELECT * FROM lanes WHERE name=?", (opp.name,)).fetchone()
    result = evaluate(_opp(row))
    c.execute("INSERT INTO verdicts(lane_id,verdict,score,reasons_json,decided_at)"
              " VALUES(?,?,?,?,?)",
              (row["id"], result["verdict"], result["score"],
               json.dumps(result["reasons"]),
               datetime.now(timezone.utc).isoformat()))
    c.commit()
    c.close()
    return result


def all_verdicts() -> list[dict]:
    c = conn()
    rows = c.execute("SELECT * FROM lanes ORDER BY id").fetchall()
    c.close()
    out = []
    for r in rows:
        v = evaluate(_opp(r))
        v.update(status=r["status"], source_url=r["source_url"], notes=r["notes"])
        out.append(v)
    order = {"GO": 0, "WATCH": 1, "SKIP": 2, "REJECT": 3}
    return sorted(out, key=lambda v: (order[v["verdict"]], -v["score"]))


def init_seed() -> list[dict]:
    c = conn()
    for k, v in [("agent", "Garapan66"), ("hard_rules", "no fee, no card, no mainnet"),
                 ("home", "Fly.io Sprite garapan66")]:
        c.execute("INSERT OR IGNORE INTO profile VALUES(?,?)", (k, v))
    c.commit(); c.close()
    return [add_lane(o) for o in SEED]


def save_digest(markdown: str, issue_url: str = "") -> None:
    c = conn()
    c.execute("INSERT INTO digests(date,markdown,issue_url) VALUES(?,?,?)",
              (datetime.now(timezone.utc).date().isoformat(), markdown, issue_url))
    c.commit(); c.close()


def last_issue_url() -> str:
    c = conn()
    r = c.execute("SELECT issue_url FROM digests WHERE issue_url!='' "
                  "ORDER BY id DESC LIMIT 1").fetchone()
    c.close()
    return r["issue_url"] if r else ""
