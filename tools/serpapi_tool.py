from __future__ import annotations

"""
SerpApi — Google Flights engine integration.

Sign up free at https://serpapi.com (250 searches / month on the free plan).
A local counter at ~/.travel_agent_serpapi.json tracks monthly usage
and enforces a hard stop at SEARCH_LIMIT (default 245) to keep 5 in reserve.
"""

import calendar
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

import httpx

# ── Configuration ──────────────────────────────────────────────────────────────

_SERPAPI_URL = "https://serpapi.com/search"
_USAGE_FILE  = Path.home() / ".travel_agent_serpapi.json"

SEARCH_LIMIT = 245  # hard stop — 5 held in reserve on the 250/month free tier
_WARN_AT     = 235  # soft warning threshold

# City → IATA quick-lookup
_CITY_IATA: dict[str, str] = {
    # Germany
    "frankfurt": "FRA",
    "munich": "MUC",     "münchen": "MUC",
    "berlin": "BER",
    "düsseldorf": "DUS", "dusseldorf": "DUS",
    "hamburg": "HAM",
    "stuttgart": "STR",
    "cologne": "CGN",    "köln": "CGN",    "koln": "CGN",
    "nuremberg": "NUE",  "nürnberg": "NUE",
    "hannover": "HAJ",
    "bremen": "BRE",
    "leipzig": "LEJ",
    "dortmund": "DTM",
    # Algeria
    "algiers": "ALG",    "alger": "ALG",
    "oran": "ORN",
    "constantine": "CZL",
    "annaba": "AAE",
    # Common hubs
    "paris": "CDG",      "london": "LHR",  "amsterdam": "AMS",
    "madrid": "MAD",     "rome": "FCO",    "barcelona": "BCN",
    "vienna": "VIE",     "zurich": "ZRH",  "istanbul": "IST",
    "dubai": "DXB",
}

# Thread lock so parallel calls don't race on the usage file
_usage_lock = threading.Lock()


# ── Public exceptions ──────────────────────────────────────────────────────────

class SerpApiError(Exception):
    pass


class SearchLimitReached(SerpApiError):
    pass


# ── Usage tracking ─────────────────────────────────────────────────────────────

def get_usage() -> dict:
    """Return {month: 'YYYY-MM', count: int} for the current month."""
    current = date.today().strftime("%Y-%m")
    if _USAGE_FILE.exists():
        try:
            data = json.loads(_USAGE_FILE.read_text())
            if data.get("month") == current:
                return data
        except (json.JSONDecodeError, KeyError):
            pass
    return {"month": current, "count": 0}


def _consume(n: int) -> dict:
    """
    Atomically allocate n searches.
    Returns the updated usage dict.
    Raises SearchLimitReached if there isn't enough budget.
    """
    with _usage_lock:
        data = get_usage()
        remaining = SEARCH_LIMIT - data["count"]
        if remaining <= 0:
            raise SearchLimitReached(
                f"Monthly search limit reached ({data['count']}/{SEARCH_LIMIT}). "
                f"Resets on the 1st of next month."
            )
        if n > remaining:
            raise SearchLimitReached(
                f"Not enough search budget: need {n}, only {remaining} remaining "
                f"({data['count']}/{SEARCH_LIMIT} used this month)."
            )
        data["count"] += n
        _USAGE_FILE.write_text(json.dumps(data))

        if data["count"] >= _WARN_AT:
            left = SEARCH_LIMIT - data["count"]
            print(
                f"\n  ⚠  SerpApi: {data['count']}/{SEARCH_LIMIT} searches used "
                f"this month — {left} remaining.\n"
            )
        return data


# ── Public helpers ─────────────────────────────────────────────────────────────

def is_configured() -> bool:
    return bool(os.getenv("SERPAPI_API_KEY", "").strip())


def city_to_iata(city: str) -> str:
    return _CITY_IATA.get(city.strip().lower(), city.strip().upper()[:3])


def search_cheapest_dates(
    origin_iata: str,
    destination_iata: str,
    duration: int,
    year_month: str,
    max_results: int = 6,
    sample_every_n_days: int = 4,
) -> list[dict]:
    """
    Find the cheapest round-trip date windows for a route within a given month.

    Samples one departure date every N days across the month (default: every 4 days
    → ~8 API calls for a 31-day month). Searches run in parallel.

    Args:
        origin_iata:      e.g. "FRA"
        destination_iata: e.g. "ALG"
        duration:         length of stay in nights (e.g. 10)
        year_month:       "YYYY-MM" (e.g. "2026-07")
        max_results:      cheapest options to return (sorted ascending by price)
        sample_every_n_days: spacing between sampled departure dates

    Returns:
        List of dicts: {departureDate, returnDate, price_eur, airline}
    """
    year, month = int(year_month[:4]), int(year_month[5:7])
    last_day = calendar.monthrange(year, month)[1]

    # Build sample dates
    sample_dates: list[date] = []
    d = date(year, month, 1)
    end = date(year, month, last_day)
    while d <= end:
        sample_dates.append(d)
        d += timedelta(days=sample_every_n_days)

    # Trim to available budget
    usage = get_usage()
    available = min(len(sample_dates), SEARCH_LIMIT - usage["count"])
    if available <= 0:
        raise SearchLimitReached(
            f"No searches left this month ({usage['count']}/{SEARCH_LIMIT} used)."
        )
    if available < len(sample_dates):
        print(
            f"\n  ⚠  Budget limited: sampling {available} dates "
            f"(wanted {len(sample_dates)}).\n"
        )
        sample_dates = sample_dates[:available]

    # Allocate the budget upfront (atomic)
    _consume(len(sample_dates))

    api_key = _api_key()
    results: list[dict] = []

    def _fetch_one(dep_date: date) -> dict | None:
        ret_date = dep_date + timedelta(days=duration)
        try:
            data = _call_serpapi({
                "engine":        "google_flights",
                "departure_id":  origin_iata,
                "arrival_id":    destination_iata,
                "outbound_date": dep_date.isoformat(),
                "return_date":   ret_date.isoformat(),
                "type":          "1",
                "currency":      "EUR",
                "hl":            "en",
                "api_key":       api_key,
            })
            all_flights = data.get("best_flights", []) + data.get("other_flights", [])
            if not all_flights:
                return None
            cheapest = min(all_flights, key=lambda f: f.get("price", float("inf")))
            airline = ""
            segs = cheapest.get("flights", [])
            if segs:
                airline = segs[0].get("airline", "")
            return {
                "departureDate": dep_date.isoformat(),
                "returnDate":    ret_date.isoformat(),
                "price_eur":     float(cheapest.get("price", 0)),
                "airline":       airline,
            }
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(_fetch_one, d): d for d in sample_dates}
        for future in as_completed(futures):
            result = future.result()
            if result and result["price_eur"] > 0:
                results.append(result)

    return sorted(results, key=lambda x: x["price_eur"])[:max_results]


def search_flights(
    origin_iata: str,
    destination_iata: str,
    departure_date: str,
    return_date: str | None,
    adults: int,
    children: list[int],
    non_stop: bool = False,
    max_results: int = 5,
) -> list[dict]:
    """
    Search for flight offers on specific dates. Costs 1 API call.

    Returns the raw SerpApi best_flights + other_flights list.
    """
    _consume(1)
    api_key = _api_key()

    params: dict = {
        "engine":        "google_flights",
        "departure_id":  origin_iata,
        "arrival_id":    destination_iata,
        "outbound_date": departure_date,
        "type":          "1" if return_date else "2",
        "adults":        adults,
        "currency":      "EUR",
        "hl":            "en",
        "api_key":       api_key,
    }
    if return_date:
        params["return_date"] = return_date
    if children:
        params["children"] = len(children)
    if non_stop:
        params["stops"] = "0"

    data = _call_serpapi(params)
    all_flights = data.get("best_flights", []) + data.get("other_flights", [])
    return all_flights[:max_results]


def format_offers_for_agent(
    offers: list[dict],
    origin: str,
    destination: str,
) -> str:
    """Convert raw SerpApi Google Flights results into readable text for Claude."""
    if not offers:
        return (
            "No flight offers returned by Google Flights (via SerpApi) "
            "for this route and date."
        )

    lines = [
        f"Live flight data from Google Flights ({len(offers)} option(s)). "
        f"Route: {origin} → {destination}\n"
    ]

    for i, offer in enumerate(offers, 1):
        price         = offer.get("price", "N/A")
        total_dur     = offer.get("total_duration", 0)
        dur_str       = f"{total_dur // 60}h {total_dur % 60}m" if total_dur else "N/A"
        segments      = offer.get("flights", [])
        stops         = len(segments) - 1
        stop_label    = "non-stop" if stops == 0 else f"{stops} stop(s)"

        seg_lines: list[str] = []
        for seg in segments:
            dep      = seg.get("departure_airport", {})
            arr      = seg.get("arrival_airport", {})
            airline  = seg.get("airline", "")
            fn       = seg.get("flight_number", "")
            seg_dur  = seg.get("duration", 0)
            seg_str  = f"{seg_dur // 60}h {seg_dur % 60}m" if seg_dur else ""
            seg_lines.append(
                f"    {airline} {fn}  "
                f"{dep.get('id','')} {dep.get('time','')} → "
                f"{arr.get('id','')} {arr.get('time','')}  {seg_str}"
            )

        for lv in offer.get("layovers", []):
            lv_dur = lv.get("duration", 0)
            lv_str = f"{lv_dur // 60}h {lv_dur % 60}m" if lv_dur else ""
            seg_lines.append(f"    ↔ Layover at {lv.get('name','')}: {lv_str}")

        lines.append(
            f"[{i}] Price: €{price}  |  {stop_label}  |  Total: {dur_str}\n"
            + "\n".join(seg_lines)
        )

    return "\n\n".join(lines)


# ── Internal ───────────────────────────────────────────────────────────────────

def _api_key() -> str:
    key = os.getenv("SERPAPI_API_KEY", "").strip()
    if not key:
        raise SerpApiError(
            "SERPAPI_API_KEY not set — sign up free at https://serpapi.com"
        )
    return key


def _call_serpapi(params: dict) -> dict:
    with httpx.Client(timeout=30) as client:
        resp = client.get(_SERPAPI_URL, params=params)
        if not resp.is_success:
            try:
                error = resp.json().get("error", resp.text)
            except Exception:
                error = resp.text
            raise SerpApiError(f"SerpApi {resp.status_code}: {error}")
        return resp.json()
