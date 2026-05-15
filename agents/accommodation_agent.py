import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from .base_agent import BaseAgent
from tools import apify_tool

# ── System prompt used for BOTH paths ────────────────────────────────────────

ANALYSIS_SYSTEM = """You are an Accommodation Analysis Agent. You receive live hotel data
and must apply strict filtering criteria to surface the top 3 cheapest options.

Strict criteria — ONLY include hotels that satisfy ALL of the following:
- 3 to 4 stars OR guest rating of 7.0 to 10.0
- Located within 2 miles (3.2 km) of the city center
- Family-friendly if children are present

Your job:
1. Read through all hotels provided.
2. Exclude any that fail the star/rating criteria.
3. Exclude any that are more than 2 miles / 3.2 km from the city center
   (use distance field if present; otherwise use your knowledge of the address).
4. Sort the remaining hotels by total price, cheapest first.
5. Return EXACTLY the top 3 as a well-formatted markdown table with columns:
   Rank | Hotel Name | Stars | Rating | Price/Night | Total (stay) | Distance to Centre | Booking Link

Then add a short paragraph highlighting the best overall value pick and any
family-friendly perks (cots, family rooms, pool, playground, etc.).

If fewer than 3 hotels pass the criteria, show all that do and explain transparently."""

FALLBACK_SYSTEM = """You are an Accommodation Search Agent specialising in finding
affordable, high-quality hotels when live pricing data is unavailable.

Strict criteria — ONLY include hotels that satisfy ALL of the following:
- 3 to 4 stars OR guest rating of 7.0 to 10.0
- Located within 2 miles (3.2 km) of the city center
- Family-friendly if children are present

Search strategy:
1. Search for well-known hotels in the destination that typically meet the criteria.
2. For each candidate note: name, typical star rating, typical guest score, typical
   price range, distance from city center, family-friendly features.
3. Sort by price (cheapest first).

Output a markdown table with exactly 3 rows (cheapest → most expensive).
Columns: Rank | Hotel Name | Stars | Rating | Est. Price/Night | Est. Total | Distance | Notes

Add a clear disclaimer at the top:
> ⚠️ Live prices could not be retrieved. Figures below are estimates — verify on
> Booking.com before booking.

Then add direct Booking.com search links for the destination and dates."""


class AccommodationAgent(BaseAgent):
    def search(
        self,
        destination: str,
        check_in: str,
        check_out: str,
        adults: int,
        children: list[int],
    ) -> str:
        if apify_tool.is_configured():
            return self._search_with_apify(
                destination, check_in, check_out, adults, children
            )
        return self._search_with_web(
            destination, check_in, check_out, adults, children
        )

    # ── Path 1: live prices via Apify ────────────────────────────────────────

    def _search_with_apify(
        self,
        destination: str,
        check_in: str,
        check_out: str,
        adults: int,
        children: list[int],
    ) -> str:
        from datetime import date

        try:
            ci = date.fromisoformat(check_in)
            co = date.fromisoformat(check_out)
            nights = (co - ci).days
        except ValueError:
            nights = 1

        child_info = (
            f"{len(children)} child(ren) aged {', '.join(str(a) for a in children)}"
            if children
            else "no children"
        )

        try:
            hotels = apify_tool.search_hotels(
                destination=destination,
                check_in=check_in,
                check_out=check_out,
                adults=adults,
                children=children,
                max_items=20,
                min_score=7.0,
                star_ratings=["3", "4"],
            )
        except apify_tool.ApifyError as e:
            # Apify failed — fall back gracefully
            return (
                f"> ⚠️ Apify scraper encountered an error: {e}\n\n"
                + self._search_with_web(destination, check_in, check_out, adults, children)
            )

        hotel_data = apify_tool.format_for_agent(hotels, nights)

        message = (
            f"Destination: {destination}\n"
            f"Stay: {check_in} → {check_out} ({nights} night(s))\n"
            f"Guests: {adults} adult(s), {child_info}\n\n"
            f"--- LIVE HOTEL DATA FROM BOOKING.COM (via Apify) ---\n\n"
            f"{hotel_data}\n\n"
            f"Apply the strict criteria (3-4★ or rating 7+, within 2 miles of city "
            f"center, family-friendly) and return the top 3 cheapest hotels."
        )

        return self._run(ANALYSIS_SYSTEM, message)

    # ── Path 2: web search fallback (no Apify key) ───────────────────────────

    def _search_with_web(
        self,
        destination: str,
        check_in: str,
        check_out: str,
        adults: int,
        children: list[int],
    ) -> str:
        child_info = (
            f"{len(children)} child(ren) aged {', '.join(str(a) for a in children)}"
            if children
            else "no children"
        )
        message = (
            f"Find the 3 cheapest hotels in {destination} meeting the strict criteria.\n"
            f"Check-in: {check_in} | Check-out: {check_out}\n"
            f"Guests: {adults} adult(s), {child_info}\n\n"
            f"Search Booking.com, Agoda, Hotels.com. Only include hotels within 2 miles "
            f"of the city center with 3-4 stars or guest rating 7+. Sort cheapest first."
        )
        return self._run(FALLBACK_SYSTEM, message)
