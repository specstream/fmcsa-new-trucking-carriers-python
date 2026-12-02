"""Trucking companies FMCSA newly registers, from SpecStream. Python standard library only.

    python new_carriers.py monitor                    the monitor's tiers, coverage and checkout links (no key)
    python new_carriers.py states                     new USDOT numbers in the last 30 days, by state (no key)
    python new_carriers.py sample --state texas       the 10 newest new carriers in a state, free (no key)
    python new_carriers.py rows --state texas --max-cents 0       prices the rows waiting (key)
    python new_carriers.py rows --state texas --max-cents 500 --csv texas.csv   up to $5 of rows (key)

A new carrier is a company whose USDOT number FMCSA added to its register in the window, read from the
FMCSA Company Census File; each row carries the date FMCSA added it and its FMCSA SAFER link.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("SPECSTREAM_API_BASE", "https://api.specstream.ai").rstrip("/")
USER_AGENT = "fmcsa-new-trucking-carriers-python/1.0"
NEW_PAGE = "/data/carriers/new"


class SpecStreamError(RuntimeError):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(f"HTTP {status} {code}: {message}")
        self.status, self.code = status, code


def _get(path: str, params: dict | None = None, key: str | None = None) -> dict:
    query = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v not in (None, "")})
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    url = f"{API}{path}" + (f"?{query}" if query else "")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        with error:
            try:
                err = json.load(error).get("error") or {}
            except ValueError:
                err = {}
        raise SpecStreamError(error.code, err.get("code", "error"), err.get("message", error.reason)) from None


def page_for(state: str | None) -> str:
    """/data/carriers/new, or /data/carriers/new/<state> for a state name such as 'texas' or 'new-york'."""
    if not state:
        return NEW_PAGE
    slug = state.strip().lower().replace(" ", "-")
    if not slug.replace("-", "").isalpha():
        raise ValueError(f"not a state name: {state!r}")
    return f"{NEW_PAGE}/{slug}"


def monitor() -> dict:
    """The New Trucking Carriers Monitor: tiers ($199/mo a state, $499/mo all US), coverage, every state's
    30 day count and checkout link. Public, no key."""
    return _get("/v1/data/carriers/feeds").get("data") or {}


def states() -> list[dict]:
    """Every state with its code, name, new carriers in the last 30 days and monitor checkout link, most first."""
    found = monitor().get("states") or []
    return sorted(found, key=lambda s: -(s.get("new_carriers_30_days") or 0))


def sample(state: str | None = None) -> dict:
    """The 10 newest new carriers of the US or one state: columns, rows and the list's total. Free, no key.
    Street, Phone and Email are blank in a sample and filled in paid rows where FMCSA publishes them."""
    return _get("/v1/data/lists/sample", {"page": page_for(state), "format": "json"})


def rows(state: str | None = None, max_cents: int = 0, since: str | None = None, key: str | None = None) -> dict:
    """New carriers dated on or after `since`, oldest first, following the cursor until max_cents is spent.
    max_cents=0 prices them and returns none. A row costs 5 cents the first time your account takes it;
    a row it had comes again free."""
    key = key or os.environ.get("SPECSTREAM_API_KEY", "")
    if not key:
        raise SpecStreamError(401, "missing_api_key", "Set SPECSTREAM_API_KEY: https://specstream.ai/workspace")
    params = {"page": page_for(state), "since": since, "limit": 1000}
    if max_cents <= 0:
        priced = _get("/v1/data/lists/rows", {**params, "max_cents": 0}, key)
        return {"rows": [], "spent_cents": 0, "columns": priced.get("columns") or [],
                "new_rows_waiting": priced.get("new_rows_waiting"), "price_cents_all": priced.get("price_cents_all")}
    out, spent, cursor, columns = [], 0, None, []
    while True:
        budget = max_cents
        budget -= spent
        if budget <= 0:
            break
        reply = _get("/v1/data/lists/rows", {**params, "cursor": cursor, "max_cents": budget}, key)
        columns = columns or reply.get("columns") or []
        out.extend(reply.get("rows") or [])
        spent += int(reply.get("price_cents") or 0) if reply.get("charged_rows") else 0
        cursor = reply.get("next_cursor")
        if not cursor:
            break
    return {"rows": out, "spent_cents": spent, "columns": columns}


def write_csv(found: dict, path: str) -> int:
    columns = list(found.get("columns") or [])
    with open(path, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(columns)
        for row in found.get("rows") or []:
            writer.writerow(["" if row.get(c) is None else row.get(c) for c in columns])
    return len(found.get("rows") or [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Trucking companies FMCSA newly registers, from SpecStream")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("monitor", help="tiers, coverage and checkout links")
    sub.add_parser("states", help="new carriers in the last 30 days, by state")
    for name in ("sample", "rows"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--state", help="a state name such as texas or new-york; the whole US when left out")
        cmd.add_argument("--csv", help="write the rows to this CSV file")
        if name == "rows":
            cmd.add_argument("--max-cents", type=int, default=0, help="the most to spend (0 prices only)")
            cmd.add_argument("--since", help="rows FMCSA added on or after YYYY-MM-DD")
    args = parser.parse_args(argv)
    if args.command == "monitor":
        data = monitor()
        for tier in data.get("tiers") or []:
            print(f"{tier['name']}: ${tier['monthly_cents'] / 100:,.0f}/mo  {tier['checkout_url']}")
        print(f"coverage: {json.dumps(data.get('coverage'))}")
    elif args.command == "states":
        for s in states():
            print(f"{s['code']}  {s['name']:24} {s.get('new_carriers_30_days') or 0:>6,}  {s['checkout_url']}")
    elif args.command == "sample":
        found = sample(args.state)
        if args.csv:
            print(f"{write_csv({'columns': ['_id', '_date', *found.get('columns', [])], 'rows': found.get('rows')}, args.csv)} rows -> {args.csv}")
        for row in found.get("rows") or []:
            print(f"{row.get('Added by FMCSA')}  USDOT {row.get('USDOT number'):>8}  {row.get('State')}  {row.get('Power units') or 0:>3} units  {row.get('Legal name')}")
        print(f"{found.get('total_rows'):,} new carriers in the list; the full rows with a key, or weekly by the monitor.")
    else:
        found = rows(args.state, args.max_cents, args.since)
        if args.max_cents <= 0:
            print(f"{found['new_rows_waiting']} new rows waiting, {found['price_cents_all']} cents for all. Rerun with --max-cents.")
        else:
            if args.csv:
                write_csv({"columns": ["_id", "_date", *found["columns"]], "rows": found["rows"]}, args.csv)
            print(f"{len(found['rows'])} rows, {found['spent_cents']} cents" + (f" -> {args.csv}" if args.csv else ""))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SpecStreamError as error:
        sys.exit(str(error))
