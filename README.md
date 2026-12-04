# New trucking carriers from FMCSA, in Python

A zero dependency Python kit for the trucking companies FMCSA newly registers: every new USDOT number, by state, with USDOT number, docket, address, phone, email, power units, drivers, cargo, operation, the date FMCSA added it, and its FMCSA SAFER link. It reads [SpecStream's New Trucking Carriers Monitor](https://specstream.ai/carriers-monitor?src=gh-fmcsa-new) and [carrier data](https://specstream.ai/data/carriers): 2,226,052 active carriers on the FMCSA register, and 10,761 new USDOT numbers from October 20 to November 19, 2026, about 2,500 a week across the US.

Who uses it: truck insurance agents, freight factoring, fuel card, ELD and compliance sellers, and equipment dealers who reach a new carrier in its first weeks.

```bash
python new_carriers.py states                     # new USDOT numbers in the last 30 days, by state, no key
python new_carriers.py sample --state texas       # the 10 newest in Texas, free, no key
python new_carriers.py rows --state texas --max-cents 500 --csv texas.csv     # up to $5 of rows, with a key
```

## No key

| Call | Gives |
|---|---|
| `monitor()` | the monitor's tiers, coverage (new carriers in 30 days, states, newest day added) and checkout links |
| `states()` | all 50 states, DC and Puerto Rico: code, name, new carriers in the last 30 days, monitor checkout link, most first |
| `sample(state)` | the 10 newest new carriers of the US or one state, with the list's total; Street, Phone and Email are blank in a sample |

## With a key

`rows(state, max_cents, since)` returns the new carriers FMCSA added on or after `since`, oldest first, following the cursor until `max_cents` is spent. `max_cents=0` (the default) prices the rows waiting and reads none. A row costs 5 cents the first time your account takes it, and a row it already had comes again free, so a weekly pull pays for new carriers only. Get a key at [specstream.ai/workspace](https://specstream.ai/workspace). Rows are paid from purchased credit, such as the $49 of API credit in the [Monthly Pro Pass](https://specstream.ai/v1/billing/credit-plans/checkout?plan=starter); the free sign up credit covers searches and page reads.

[`recipes/weekly_new_carriers.py`](recipes/weekly_new_carriers.py) runs from cron: it remembers the last day it loaded, pulls the new carriers of your states after it within one budget, keeps those with at least `--min-units` power units, and appends them to one CSV.

```bash
SPECSTREAM_API_KEY=... python recipes/weekly_new_carriers.py --states texas,oklahoma,louisiana --max-cents 1000 --csv new_carriers.csv
```

## Or a weekly file by email

The [New Trucking Carriers Monitor](https://specstream.ai/carriers-monitor) sends every trucking company FMCSA newly registers as CSV and JSON each week, with a link in the email: $199/mo for one state, $499/mo for all 50 states, DC and Puerto Rico. The first file arrives right after checkout with the past 7 days. Checkout is by card through Stripe; you cancel in the Stripe billing portal. `python new_carriers.py states` prints each state's checkout link.

| States with the most new carriers, October 20 to November 19, 2026 | New USDOT numbers |
|---|---|
| Texas | 1,323 |
| California | 1,046 |
| Florida | 890 |
| Georgia | 532 |

## Check it live without a key

```bash
python check_live.py
```

```
monitor: 10,761 new USDOT numbers in 30 days, newest added 2026-11-17
  Single State New Carriers Monitor: $199/mo
  All US New Carriers Monitor: $499/mo
top states: Texas 1,323, California 1,046, Florida 890 (52 in all)
sample of New trucking companies in Texas: 10 rows of 1,323, Phone and Email blank: True
rows with a made up key: 401 invalid_token, no rows read. Set SPECSTREAM_API_KEY for rows.
```

The monitor, the states and the sample are free, and a made up key is refused before any row is read, so the check spends nothing.

## Test

```bash
python -m unittest discover -s tests -v
```

The tests run against a local stand-in for the carriers routes ([`tests/mock_carriers.py`](tests/mock_carriers.py)): state names to pages, the monitor and states read with no key (a state with a null count sorted last), a free sample with blank Phone and Email, an unknown state's 404, rows priced by default, rows following the cursor within a budget, a missing and a refused key, the command line, and the weekly recipe keeping rows with enough power units and remembering the newest day. They need no key and spend nothing. Python 3.9 or later, standard library only.

For the whole carrier register by state, cargo and fleet size, and US WARN layoff notices, see [fmcsa-trucking-warn-layoffs-python](https://github.com/specstream/fmcsa-trucking-warn-layoffs-python).

## Prices

| | Price |
|---|---|
| Fast search (`speed: "fast"`), up to 10 results | $1 per 1,000 searches, 937 ms median over 6,548 live calls in the 7 days to December 1, 2026 |
| Default search, with a cited answer when the question has one | $5 per 1,000 searches |
| Extract, a page read as Markdown | $0.80 per 1,000 pages read |
| Free credit on sign up | $2, which is 2,000 fast searches or 2,500 pages read, no card |
| [Monthly Pro Pass](https://specstream.ai/v1/billing/credit-plans/checkout?plan=starter) | $49 a month: 5,000 ready list rows a month and $49 of API credit |

SpecStream is the live web data engine: first on WideSearch and 99 on SimpleQA Verified ([benchmarks](https://specstream.ai/benchmarks)).

## Links

* New Trucking Carriers Monitor: [specstream.ai/carriers-monitor](https://specstream.ai/carriers-monitor)
* New carriers list: [specstream.ai/data/carriers/new](https://specstream.ai/data/carriers/new)
* All monitors: [specstream.ai/monitoring](https://specstream.ai/monitoring)
* Search API: [specstream.ai/search-api](https://specstream.ai/search-api)
* Extract API: [specstream.ai/extract-api](https://specstream.ai/extract-api)
* API reference: [specstream.ai/docs/api](https://specstream.ai/docs/api)
* Prices: [specstream.ai/pricing](https://specstream.ai/pricing)
* Get a key: [specstream.ai/workspace](https://specstream.ai/workspace)

## Related data and plans

* New carriers every week: [carriers monitor](https://specstream.ai/carriers-monitor)
* Open samples with DOIs: [global freight and logistics companies](https://zenodo.org/records/24810784) and [US WARN notices 2025 to 2026](https://zenodo.org/records/24814065)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT
