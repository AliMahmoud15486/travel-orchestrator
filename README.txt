================================================================================
  MULTI-AGENT TRAVEL ORCHESTRATOR
  Powered by Claude (Anthropic) — claude-sonnet-4-6
================================================================================

WHAT IT DOES
------------
A CLI travel planner that dispatches four specialized AI agents in parallel to
research your trip, then synthesizes everything into a single clean itinerary.

  Agent                  What it finds
  ---------------------  -------------------------------------------------------
  Transportation Agent   Top 3 cheapest options — flights, trains, buses
  Accommodation Agent    Top 3 hotels (3-4 star, rated 7+, within 2 mi of center)
  Activities Agent       4-6 family-friendly attractions for your children's ages
  Dining Agent           4-5 verified restaurants matching your dietary preference

All four agents run simultaneously. A master orchestrator reads their findings
and writes a concise executive summary on top of the full itinerary.


REQUIREMENTS
------------
  - Python 3.10 or higher
  - An Anthropic API key  →  https://console.anthropic.com/
  - (Optional) An Apify API key for live Booking.com hotel prices
      →  https://console.apify.com/account/integrations
      Without it, the accommodation agent falls back to estimated prices.


SETUP
-----
  1. Navigate to this folder:
       cd travel-orchestrator

  2. Create and activate a virtual environment (recommended):
       python -m venv .venv
       source .venv/bin/activate          # Mac / Linux
       .venv\Scripts\activate             # Windows

  3. Install dependencies:
       pip install -r requirements.txt

  4. Configure your API key:
       cp .env.example .env
       # Open .env and replace "your_api_key_here" with your Anthropic key
       # Optionally add your Apify key for live hotel prices


USAGE
-----
  python main.py

  The CLI will prompt you for:
    - Departure city
    - Destination city
    - Check-in date  (e.g. 2026-06-01)
    - Check-out date (e.g. 2026-06-05)
    - Number of adults
    - Number of children (and each child's age)
    - Dietary preference:
        1 - Halal
        2 - Vegetarian
        3 - Vegan
        4 - None (show all restaurants)

  Confirm, and the four agents spin up in parallel. Results appear as each
  agent finishes, followed by a full itinerary summary.


PROJECT STRUCTURE
-----------------
  travel-orchestrator/
  ├── main.py                       Entry point — collects trip details via CLI
  ├── orchestrator.py               Runs sub-agents in parallel, synthesizes output
  ├── agents/
  │   ├── base_agent.py             Shared Claude + web-search tool-use loop
  │   ├── transportation_agent.py   Finds cheapest flights, trains, and buses
  │   ├── accommodation_agent.py    Finds affordable city-center hotels
  │   ├── activities_agent.py       Curates age-appropriate activities
  │   └── dining_agent.py           Verifies dietary-compliant restaurants
  ├── tools/
  │   └── apify_tool.py             Optional Apify integration for hotel pricing
  ├── utils/
  │   └── display.py                Rich terminal formatting and output helpers
  ├── requirements.txt
  ├── .env.example                  API key template — copy to .env
  └── README.txt                    This file


DEPENDENCIES
------------
  anthropic>=0.40.0      Claude API client (tool use + prompt caching)
  ddgs>=9.0.0            DuckDuckGo web search — no extra API key needed
  rich>=13.7.0           Terminal formatting and progress display
  python-dotenv>=1.0.0   Loads .env file


NOTES
-----
  - Prices and availability are indicative. Always verify on the booking
    platform before purchasing.
  - Web search uses DuckDuckGo — no additional API key required.
  - Each agent uses Claude's tool-use loop with prompt caching to keep costs low.
  - If an agent fails (e.g. network error), the others continue and the
    itinerary is built from whatever results are available.

================================================================================
