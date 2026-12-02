"""Live check with no key: the monitor, the states and a free sample, and a made up key refused.
Spends nothing: these routes are free, and a refused key reads no rows.

    python check_live.py
"""

import new_carriers as nc

data = nc.monitor()
print(f"monitor: {data['coverage']['new_carriers_30_days']:,} new USDOT numbers in 30 days, newest added {data['coverage']['newest_added']}")
for tier in data["tiers"]:
    print(f"  {tier['name']}: ${tier['monthly_cents'] // 100}/mo")
top = nc.states()[:3]
print("top states:", ", ".join(f"{s['name']} {s['new_carriers_30_days']:,}" for s in top), f"({len(nc.states())} in all)")
found = nc.sample("texas")
print(f"sample of {found['title']}: {len(found['rows'])} rows of {found['total_rows']:,}, Phone and Email blank: {all(not r.get('Phone') and not r.get('Email') for r in found['rows'])}")
try:
    nc.rows("texas", key="made-up-key")
    raise SystemExit("expected a 401 for a made up key")
except nc.SpecStreamError as error:
    assert error.status == 401, error
    print(f"rows with a made up key: {error.status} {error.code}, no rows read. Set SPECSTREAM_API_KEY for rows.")
