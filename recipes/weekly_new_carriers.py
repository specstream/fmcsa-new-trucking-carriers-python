"""Every week, the trucking companies FMCSA newly registered in your states, appended to one CSV.

    SPECSTREAM_API_KEY=... python recipes/weekly_new_carriers.py --states texas,oklahoma --max-cents 1000 --csv new_carriers.csv

Run it from cron or any scheduler. It remembers the last day it loaded in <csv>.since and asks only for
rows FMCSA added after it, so each run pays for new carriers only (5 cents a row the first time).
Rows are kept when they have at least --min-units power units (1 by default).
"""

import argparse
import csv
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import new_carriers as nc  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--states", required=True, help="comma separated state names, such as texas,new-york")
    parser.add_argument("--max-cents", type=int, required=True, help="the most one run may spend, in all")
    parser.add_argument("--csv", default="new_carriers.csv")
    parser.add_argument("--min-units", type=int, default=1)
    args = parser.parse_args(argv)
    marker = args.csv + ".since"
    since = (date.today() + timedelta(days=-7)).isoformat()
    if os.path.exists(marker):
        with open(marker) as f:
            since = f.read().strip() or since
    budget, kept, newest, columns = args.max_cents, [], since, None
    for state in [s.strip() for s in args.states.split(",") if s.strip()]:
        if budget <= 0:
            print(f"{state}: skipped, the run's budget is spent")
            continue
        found = nc.rows(state, max_cents=budget, since=since)
        budget -= found["spent_cents"]
        columns = columns or ["_id", "_date", *found["columns"]]
        for row in found["rows"]:
            units = int(row.get("Power units") or 0) if str(row.get("Power units") or "0").isdigit() else 0
            if units >= args.min_units:
                kept.append(row)
            newest = max(newest, row.get("_date") or newest)
        print(f"{state}: {len(found['rows'])} new carriers, {found['spent_cents']} cents")
    if kept:
        fresh = not os.path.exists(args.csv)
        with open(args.csv, "a", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            if fresh:
                writer.writerow(columns)
            for row in kept:
                writer.writerow(["" if row.get(c) is None else row.get(c) for c in columns])
    with open(marker, "w") as f:
        f.write(newest)
    print(f"{len(kept)} rows kept -> {args.csv}; next run asks for rows after {newest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
