"""
Apify integration for live Booking.com hotel price scraping.

Actor used: dtrungtin/booking-scraper
Docs:       https://apify.com/dtrungtin/booking-scraper
"""

import os
import time
from typing import Optional
import httpx

APIFY_BASE_URL = "https://api.apify.com/v2"
BOOKING_ACTOR_ID = "dtrungtin/booking-scraper"

# How long to wait between status polls (seconds)
POLL_INTERVAL = 5
# Maximum total wait time for the actor run (seconds)
MAX_WAIT = 180


class ApifyError(Exception):
    pass


def is_configured() -> bool:
    key = os.getenv("APIFY_API_KEY", "").strip()
    return bool(key) and key != "your_apify_api_key_here"


def search_hotels(
    destination: str,
    check_in: str,
    check_out: str,
    adults: int,
    children: list[int],
    max_items: int = 20,
    min_score: float = 7.0,
    star_ratings: Optional[list] = None,
) -> list[dict]:
    """
    Run the Booking.com scraper actor on Apify and return raw hotel items.

    Args:
        destination:  City name (e.g. "Prague")
        check_in:     ISO date string "YYYY-MM-DD"
        check_out:    ISO date string "YYYY-MM-DD"
        adults:       Number of adult guests
        children:     List of child ages (e.g. [5])
        max_items:    Maximum hotels to fetch (fetch more so we can filter)
        min_score:    Minimum Booking.com guest score (7.0 = "Good")
        star_ratings: List of star counts to include, e.g. ["3", "4"]

    Returns:
        List of hotel dicts from Apify dataset.

    Raises:
        ApifyError on configuration or runtime problems.
    """
    api_key = os.getenv("APIFY_API_KEY", "").strip()
    if not api_key or api_key == "your_apify_api_key_here":
        raise ApifyError("APIFY_API_KEY is not set in .env")

    if star_ratings is None:
        star_ratings = ["3", "4"]

    actor_input = {
        "search": destination,
        "checkIn": check_in,
        "checkOut": check_out,
        "rooms": 1,
        "adults": adults,
        "children": len(children),
        "childrenAges": children,
        "currency": "EUR",
        "language": "en-gb",
        "sortBy": "price",
        "minScore": str(min_score),
        "starsCountFilter": star_ratings,
        "maxItems": max_items,
    }

    run_id = _start_run(api_key, actor_input)
    _wait_for_run(api_key, run_id)
    return _fetch_items(api_key, run_id)


def _start_run(api_key: str, actor_input: dict) -> str:
    url = f"{APIFY_BASE_URL}/acts/{BOOKING_ACTOR_ID}/runs"
    try:
        with httpx.Client(timeout=30) as client:
            resp = client.post(url, json=actor_input, params={"token": api_key})
            resp.raise_for_status()
            return resp.json()["data"]["id"]
    except httpx.HTTPStatusError as e:
        raise ApifyError(f"Failed to start Apify run: {e.response.status_code} {e.response.text}") from e
    except Exception as e:
        raise ApifyError(f"Failed to start Apify run: {e}") from e


def _wait_for_run(api_key: str, run_id: str) -> None:
    url = f"{APIFY_BASE_URL}/actor-runs/{run_id}"
    elapsed = 0
    while elapsed < MAX_WAIT:
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.get(url, params={"token": api_key})
                resp.raise_for_status()
                status = resp.json()["data"]["status"]
        except Exception as e:
            raise ApifyError(f"Failed to poll run status: {e}") from e

        if status == "SUCCEEDED":
            return
        if status in ("FAILED", "ABORTED", "TIMED-OUT"):
            raise ApifyError(f"Apify run ended with status: {status}")

    raise ApifyError(f"Apify run did not complete within {MAX_WAIT}s")


def _fetch_items(api_key: str, run_id: str) -> list[dict]:
    url = f"{APIFY_BASE_URL}/actor-runs/{run_id}/dataset/items"
    try:
        with httpx.Client(timeout=30) as client:
            resp = client.get(url, params={"token": api_key, "format": "json"})
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        raise ApifyError(f"Failed to fetch dataset items: {e}") from e


def format_for_agent(hotels: list[dict], nights: int) -> str:
    """
    Converts raw Apify hotel items into a clean text block for Claude to analyse.
    Handles variations in field names across actor versions.
    """
    if not hotels:
        return "No hotels were returned by the scraper."

    lines = [
        f"Live hotel data from Booking.com ({len(hotels)} results). "
        f"Stay duration: {nights} night(s).\n"
    ]

    for i, h in enumerate(hotels, 1):
        name        = h.get("name") or h.get("hotel_name") or "Unknown"
        stars       = h.get("stars") or h.get("starRating") or "N/A"
        rating      = h.get("rating") or h.get("reviewScore") or h.get("score") or "N/A"
        reviews     = h.get("reviews") or h.get("reviewCount") or h.get("numberOfReviews") or "N/A"
        price_night = h.get("price") or h.get("pricePerNight") or "N/A"
        currency    = h.get("currency", "EUR")
        total_price = h.get("totalPrice") or (
            round(price_night * nights, 2) if isinstance(price_night, (int, float)) else "N/A"
        )
        distance    = (
            h.get("distanceToCentre")
            or h.get("distanceToCentreKm")
            or h.get("distance")
            or "N/A"
        )
        address     = h.get("address") or h.get("location") or "N/A"
        url         = h.get("url") or h.get("bookingUrl") or "N/A"

        lines.append(
            f"[{i}] {name}\n"
            f"    Stars: {stars} | Rating: {rating}/10 | Reviews: {reviews}\n"
            f"    Price/night: {price_night} {currency} | Total ({nights}n): {total_price} {currency}\n"
            f"    Distance to centre: {distance} | Address: {address}\n"
            f"    URL: {url}\n"
        )

    return "\n".join(lines)
