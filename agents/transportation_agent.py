from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from .base_agent import BaseAgent
from tools import serpapi_tool

# ── System prompts ─────────────────────────────────────────────────────────────

SERPAPI_SYSTEM = """You are a Transportation Summary Agent. You have received live flight data
from Google Flights (via SerpApi). Your job:

1. Present all flight options as a clean markdown table ranked cheapest → most expensive.
   Columns: Rank | Airline | Flight No. | Departure | Arrival | Stops | Duration | Price (€)

2. If multiple segments exist (connecting flights), show the full routing clearly.

3. Add a short recommendation paragraph (2-3 sentences) highlighting the best overall
   value option and any important caveats (e.g. inconvenient departure times, long layovers).

4. Be strictly factual — use only the data provided. Do not invent prices or schedules."""

FALLBACK_SYSTEM = """You are a Transportation Search Agent specialising in finding the cheapest travel routes.

Your task: Search for the 3 cheapest travel options between two cities for given dates and passengers.

Search strategy — use ALL of the following searches before concluding:
1. Cheapest bus options (FlixBus, RegioJet bus, BlaBlaCar Bus)
2. Cheapest train options (national rail, RegioJet, Eurostar, etc.)
3. Cheapest flight options (low-cost carriers first — Ryanair, Wizz Air, easyJet, etc.)
4. Compare overall cost including any luggage fees

For each option collect:
- Operator name
- Mode (Bus / Train / Flight)
- Approximate adult fare (one-way)
- Child fare or discount policy
- Journey duration
- Number of connections/stops
- Booking URL or platform

Output a clean markdown table with exactly 3 rows ranked cheapest → most expensive.
Include a short recommendation paragraph at the end."""


class TransportationAgent(BaseAgent):
    def search(
        self,
        departure: str,
        destination: str,
        dates: str,
        adults: int,
        children: list[int],
    ) -> str:
        if serpapi_tool.is_configured():
            try:
                return self._search_with_serpapi(departure, destination, dates, adults, children)
            except serpapi_tool.SearchLimitReached as e:
                return f"> ⚠️ {e}\n\n" + self._search_with_web(departure, destination, dates, adults, children)
            except serpapi_tool.SerpApiError as e:
                return f"> ⚠️ Google Flights search failed: {e}\n\n" + self._search_with_web(departure, destination, dates, adults, children)

        return self._search_with_web(departure, destination, dates, adults, children)

    # ── Path 1: live flight data via SerpApi / Google Flights ─────────────────

    def _search_with_serpapi(
        self,
        departure: str,
        destination: str,
        dates: str,
        adults: int,
        children: list[int],
    ) -> str:
        origin_iata = serpapi_tool.city_to_iata(departure)
        dest_iata   = serpapi_tool.city_to_iata(destination)

        # Parse "YYYY-MM-DD → YYYY-MM-DD"
        parts = dates.split("→")
        departure_date = parts[0].strip()
        return_date    = parts[1].strip() if len(parts) > 1 else None

        offers = serpapi_tool.search_flights(
            origin_iata=origin_iata,
            destination_iata=dest_iata,
            departure_date=departure_date,
            return_date=return_date,
            adults=adults,
            children=children,
        )

        flight_data = serpapi_tool.format_offers_for_agent(offers, origin_iata, dest_iata)

        child_info = (
            f"{len(children)} child(ren) aged {', '.join(str(a) for a in children)}"
            if children
            else "no children"
        )
        message = (
            f"Route: {departure} ({origin_iata}) → {destination} ({dest_iata})\n"
            f"Dates: {dates}\n"
            f"Passengers: {adults} adult(s), {child_info}\n\n"
            f"--- LIVE FLIGHT DATA FROM GOOGLE FLIGHTS ---\n\n"
            f"{flight_data}\n\n"
            f"Present the options clearly and recommend the best value pick."
        )
        # No web search needed — data already provided
        return self._run(SERPAPI_SYSTEM, message, search_queries=[])

    # ── Path 2: web search fallback (no SerpApi key) ──────────────────────────

    def _search_with_web(
        self,
        departure: str,
        destination: str,
        dates: str,
        adults: int,
        children: list[int],
    ) -> str:
        child_info = (
            f"{len(children)} child(ren) aged {', '.join(str(a) for a in children)}"
            if children
            else "no children"
        )
        message = (
            f"Find the 3 cheapest travel options from {departure} to {destination}.\n"
            f"Travel dates: {dates}\n"
            f"Passengers: {adults} adult(s), {child_info}\n\n"
            f"Search for buses, trains, and flights. Compare total cost for all passengers. "
            f"Rank by cheapest overall."
        )
        search_queries = [
            f"cheapest flight {departure} to {destination} {dates}",
            f"FlixBus train {departure} {destination} price",
            f"Ryanair Wizz Air easyJet {departure} {destination} cheap flight",
        ]
        return self._run(FALLBACK_SYSTEM, message, search_queries=search_queries)

    def search_raw(self, message: str) -> str:
        return self._run(FALLBACK_SYSTEM, message)
