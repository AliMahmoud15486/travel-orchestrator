# Multi-Agent Travel Orchestrator

A CLI travel planner powered by Claude. Enter your trip details and four specialised AI agents run in parallel to find the cheapest flights (live from Google Flights), best-value hotels, age-appropriate activities, and verified dining options — then synthesise everything into a single itinerary.

## What it does

| Agent | Data source | Task |
|---|---|---|
| **Transportation** | Google Flights via SerpApi (live) | Cheapest flights for your dates |
| **Accommodation** | Booking.com via Apify (live) · web fallback | Top 3 hotels — 3–4★, rated 7+, within 2 miles of centre |
| **Activities** | Web search | 4–6 age-appropriate attractions |
| **Dining** | Web search | 4–5 verified restaurants matching your dietary preference |

All agents run in parallel. A master orchestrator synthesises the results into a clean, readable itinerary.

### Cheapest-dates finder

When SerpApi is configured the app can automatically find the cheapest departure dates within a given month — no need to guess dates yourself.

```
Google Flights connected  (8/245 searches used, 237 remaining)
Find the cheapest travel dates for you? [Y/n]

  Cheapest dates · FRA → ALG · 2026-07
  ┌───┬────────────┬────────────┬─────────┬────────────┐
  │ # │ Departure  │ Return     │ Airline │ Est. price │
  ├───┼────────────┼────────────┼─────────┼────────────┤
  │ 1 │ 2026-07-05 │ 2026-07-15 │ ITA     │       €394 │
  │ 2 │ 2026-07-09 │ 2026-07-19 │ ITA     │       €409 │
  └───┴────────────┴────────────┴─────────┴────────────┘
```

## Requirements

- Python 3.9+
- [Claude Code](https://claude.ai/code) installed and logged in — **no Anthropic API key needed**
- Optional: SerpApi key (live Google Flights + cheapest-dates finder)
- Optional: Apify key (live Booking.com hotel prices)

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/AliMahmoud15486/travel-orchestrator.git
cd travel-orchestrator

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API keys (both optional)
cp .env.example .env
# Edit .env — add SERPAPI_API_KEY and/or APIFY_API_KEY
```

## Usage

```bash
python main.py
```

The CLI will ask you for:
- Departure and destination cities
- Fixed dates **or** let the app find the cheapest dates in a given month
- Number of adults and children (with ages)
- Dietary preference (Halal / Vegetarian / Vegan / None)

## API keys

| Key | Where to get it | What it unlocks | Free tier |
|---|---|---|---|
| `SERPAPI_API_KEY` | [serpapi.com](https://serpapi.com) | Live Google Flights search + cheapest-dates picker | 250 searches/month |
| `APIFY_API_KEY` | [apify.com](https://apify.com) | Live Booking.com hotel prices | Free tier available |

Without these keys the agents fall back to web search for estimated prices.

A local counter at `~/.travel_agent_serpapi.json` tracks your monthly SerpApi usage and enforces a hard stop at 245 searches (keeping 5 in reserve). It resets automatically on the 1st of each month.

## Project structure

```
travel-orchestrator/
├── main.py                      # Entry point + interactive CLI
├── orchestrator.py              # Runs all sub-agents in parallel, synthesises output
├── agents/
│   ├── base_agent.py            # Shared Claude (via claude -p) + web search
│   ├── transportation_agent.py  # Google Flights (SerpApi) → web fallback
│   ├── accommodation_agent.py   # Booking.com (Apify) → web fallback
│   ├── activities_agent.py      # Family-friendly activities
│   └── dining_agent.py          # Dietary-verified restaurants
├── tools/
│   ├── serpapi_tool.py          # Google Flights API + usage tracker
│   └── apify_tool.py            # Booking.com scraper
├── utils/
│   └── display.py               # Rich terminal formatting
├── requirements.txt
├── .env.example                 # Template — copy to .env and fill in keys
└── test_run.py                  # Non-interactive test run
```

## Notes

- Runs via your local Claude Code subscription — no separate Anthropic API key or billing needed.
- Prices and availability are indicative. Always verify on the booking platform before purchasing.
- SerpApi is pointed at Google Flights' test data by default; prices reflect real routes but may differ slightly from live booking prices.
