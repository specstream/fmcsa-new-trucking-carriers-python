"""A local stand-in for SpecStream's carriers routes, for tests that need no key and spend nothing.

GET /v1/data/carriers/feeds: two tiers and three states, one with a null count.
GET /v1/data/lists/sample: two rows with blank Street, Phone and Email; 404 for an unknown page.
GET /v1/data/lists/rows: 401 without a key or with "bad-key"; max_cents=0 prices; else 2 rows a page, 5 cents a row.
"""

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COLUMNS = ["Legal name", "USDOT number", "State", "Phone", "Email", "Power units", "Added by FMCSA", "Source"]
ROWS = [
    {"_id": f"r{n}", "_date": f"2026-11-1{n}", "Legal name": f"Carrier {n} LLC", "USDOT number": str(4000000 + n), "State": "TX",
     "Phone": "", "Email": "", "Power units": str(n + -1) if n < 4 else None, "Added by FMCSA": f"2026-11-1{n}",
     "Source": f"https://safer.fmcsa.dot.gov/query.asp?query_string={4000000 + n}"}
    for n in range(1, 5)
]


class CarriersMock:
    def __init__(self):
        self.calls = []
        mock = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, body):
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                url = urllib.parse.urlsplit(self.path)
                params = dict(urllib.parse.parse_qsl(url.query))
                auth = self.headers.get("Authorization")
                mock.calls.append({"path": url.path, "params": params, "auth": auth})
                if url.path == "/v1/data/carriers/feeds":
                    return self.send(200, {"data": {"cadence": "weekly", "coverage": {"new_carriers_30_days": 10761, "states": 52, "newest_added": "2026-11-17"},
                        "tiers": [{"id": "state_monitor", "name": "Single State New Carriers Monitor", "monthly_cents": 19900, "checkout_url": "https://example.com/c?state=texas"},
                                  {"id": "all_us_carriers", "name": "All US New Carriers Monitor", "monthly_cents": 49900, "checkout_url": "https://example.com/c"}],
                        "states": [{"state": "alaska", "code": "AK", "name": "Alaska", "new_carriers_30_days": 13, "checkout_url": "https://example.com/c?state=alaska"},
                                   {"state": "texas", "code": "TX", "name": "Texas", "new_carriers_30_days": 1323, "checkout_url": "https://example.com/c?state=texas"},
                                   {"state": "guam", "code": "GU", "name": "Guam", "new_carriers_30_days": None, "checkout_url": "https://example.com/c?state=guam"}]}})
                if url.path == "/v1/data/lists/sample":
                    if params["page"] not in ("/data/carriers/new", "/data/carriers/new/texas"):
                        return self.send(404, {"error": {"code": "not_found", "message": "This page has no list for sale."}})
                    return self.send(200, {"page": params["page"], "title": "New trucking companies in Texas", "total_rows": 1323,
                                           "columns": COLUMNS, "hidden_columns": ["Phone", "Email"], "rows": ROWS[:2]})
                if url.path == "/v1/data/lists/rows":
                    if not auth or auth == "Bearer bad-key":
                        return self.send(401, {"error": {"code": "invalid_token" if auth else "missing_api_key", "message": "No."}})
                    if params["max_cents"] == "0":
                        return self.send(200, {"rows": [], "columns": COLUMNS, "new_rows_waiting": 4, "price_cents_all": 20})
                    start = int(params.get("cursor") or 0)
                    since = params.get("since") or ""
                    waiting = [r for r in ROWS if r["_date"] > since] if since else ROWS
                    batch = waiting[start:start + 2][: int(params["max_cents"]) // 5]
                    end = start + len(batch)
                    return self.send(200, {"columns": COLUMNS, "rows": batch, "charged_rows": len(batch), "price_cents": 5 * len(batch),
                                           "next_cursor": str(end) if end < len(waiting) else None})
                self.send(404, {"error": {"code": "not_found", "message": "No such route."}})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
