"""Ugliest-sweater UI (tacky on purpose, data serious). Stdlib HTTP, port 8080."""
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import digest as digest_mod
import memory
from ev_gate import Opportunity, evaluate

COLORS = {"GO": "#0a7d00", "WATCH": "#b58900", "SKIP": "#555", "REJECT": "#c00"}


def page() -> str:
    verdicts = memory.all_verdicts()
    rows = ""
    for v in verdicts:
        strike = "text-decoration:line-through;" if v["verdict"] == "REJECT" else ""
        rows += (f"<tr style='{strike}'><td style='color:{COLORS[v['verdict']]};"
                 f"font-weight:bold;font-size:1.3em'>{v['verdict']}</td>"
                 f"<td>{html.escape(v['name'])}</td><td>{v['score']}</td>"
                 f"<td>{html.escape('; '.join(v['reasons']))}</td></tr>")
    issue = memory.last_issue_url()
    issue_html = (f"<p>Latest digest issue: <a href='{html.escape(issue)}'>{html.escape(issue)}</a></p>"
                  if issue else "<p>No digest issue filed yet.</p>")
    return f"""<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content='width=device-width,initial-scale=1'>
<title>GARAPAN66</title><style>
body{{font-family:'Comic Sans MS',cursive,sans-serif;margin:0;padding:24px;
background:repeating-linear-gradient(45deg,#7a0000 0 40px,#004d00 40px 80px);color:#fff}}
.card{{background:#fff8dc;color:#222;border:8px dashed #c00;border-radius:24px;
padding:24px;max-width:900px;margin:auto;box-shadow:0 0 40px #ff0}}
h1{{text-align:center;font-size:3em;margin:0;color:#c00;text-shadow:3px 3px #0a0}}
.lights{{text-align:center;font-size:1.6em;letter-spacing:8px}}
@media (prefers-reduced-motion:no-preference){{.lights{{animation:blink 1s infinite alternate}}}}
@keyframes blink{{from{{opacity:.35}}to{{opacity:1}}}}
table{{width:100%;border-collapse:collapse}}td,th{{border:2px dotted #0a0;padding:8px}}
.badge{{display:inline-block;background:#c00;color:#fff;padding:6px 14px;border-radius:999px}}
input,button{{font:inherit;padding:6px;margin:2px}}button{{background:#0a0;color:#fff;border:0;border-radius:8px}}
</style></head><body><div class=card>
<div class=lights>🔴🟢🟡🔴🟢🟡🔴🟢🟡</div>
<h1>🎄 GARAPAN66 🎄</h1>
<p style='text-align:center'>Personal opportunity-hunting agent living on a Fly.io Sprite.
It remembers closed lanes, scores with a deterministic EV gate, and
<b>REJECTS traps out loud</b>.</p>
<p style='text-align:center'><span class=badge>no fee · no card · no mainnet</span></p>
<table><tr><th>Verdict</th><th>Lane</th><th>EV/h</th><th>Reasons</th></tr>{rows}</table>
{issue_html}
<h2>Try the gate</h2>
<form method=post action=/evaluate>
<input name=name placeholder='Lane name' required>
<input name=prize type=number placeholder='Prize $' required>
<input name=winners type=number placeholder='Winners' value=3>
<input name=field type=number placeholder='Field' value=300>
<input name=effort type=number placeholder='Effort h' value=10>
<input name=fee type=number placeholder='Entry fee $' value=0>
<label><input type=checkbox name=card> card</label>
<label><input type=checkbox name=mainnet> mainnet</label>
<button>Evaluate</button></form>
<p><a href=/digest>Markdown digest</a> · <a href=/api/lanes>JSON</a></p>
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: str, ctype="text/html; charset=utf-8", code=200):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self._send(page())
        elif self.path == "/digest":
            self._send(digest_mod.render(memory.all_verdicts()), "text/plain; charset=utf-8")
        elif self.path == "/api/lanes":
            self._send(json.dumps(memory.all_verdicts(), indent=2), "application/json")
        elif self.path == "/health":
            self._send("ok", "text/plain")
        else:
            self._send("not found", "text/plain", 404)

    def do_POST(self):
        if self.path != "/evaluate":
            return self._send("not found", "text/plain", 404)
        n = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(n).decode())
        g = lambda k, d="0": form.get(k, [d])[0]
        opp = Opportunity(name=g("name", "lane"), prize_pool_usd=float(g("prize")),
                          winners=int(float(g("winners", "1"))),
                          field_size=int(float(g("field", "100"))),
                          effort_hours=float(g("effort", "1")),
                          entry_fee_usd=float(g("fee")),
                          requires_card="card" in form,
                          requires_mainnet="mainnet" in form,
                          requires_deposit="mainnet" in form)
        result = memory.add_lane(opp)
        self._send(f"<h1 style='color:{COLORS[result['verdict']]}'>{result['verdict']}</h1>"
                   f"<p>{html.escape(result['name'])}: {html.escape('; '.join(result['reasons']))}</p>"
                   "<p><a href=/>back</a></p>")

    def log_message(self, *a):
        pass


def serve(port: int = 8080):
    memory.init_seed()
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    serve()
