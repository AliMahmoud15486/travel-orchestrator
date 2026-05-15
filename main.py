#!/usr/bin/env python3
"""
Multi-Agent Travel Orchestrator
--------------------------------
Usage:
    python main.py

Requirements:
    pip install -r requirements.txt
    Runs via your local Claude Code subscription — no separate API key needed.
    Optionally copy .env.example to .env and fill in:
      - SERPAPI_API_KEY   → live Google Flights search + cheapest-dates picker
                            Free tier: 250 searches/month (hard stop at 245)
      - APIFY_API_KEY     → live Booking.com hotel prices
"""

from dotenv import load_dotenv
from rich.console import Console
from rich.prompt import Confirm, IntPrompt, Prompt
from rich.table import Table

load_dotenv()

console = Console()


# ── Date helpers ───────────────────────────────────────────────────────────────

def _ask_dates_manually() -> tuple[str, str]:
    check_in  = Prompt.ask("  Check-in date  [dim](e.g. 2026-07-05)[/dim]").strip()
    check_out = Prompt.ask("  Check-out date [dim](e.g. 2026-07-15)[/dim]").strip()
    return check_in, check_out


def _pick_cheapest_dates(departure: str, destination: str, duration: int) -> tuple[str, str]:
    """Interactive cheapest-date picker powered by SerpApi / Google Flights."""
    from tools import serpapi_tool

    month_str = Prompt.ask("  Travel month [dim](e.g. 2026-07)[/dim]").strip()

    origin_iata = serpapi_tool.city_to_iata(departure)
    dest_iata   = serpapi_tool.city_to_iata(destination)

    # Show current budget before searching
    usage     = serpapi_tool.get_usage()
    remaining = serpapi_tool.SEARCH_LIMIT - usage["count"]
    console.print(
        f"\n  [dim]Search budget: {usage['count']}/{serpapi_tool.SEARCH_LIMIT} used "
        f"this month — {remaining} remaining.[/dim]"
    )
    console.print(
        f"  [dim]Searching cheapest dates "
        f"{origin_iata} → {dest_iata} in {month_str}…[/dim]\n"
    )

    try:
        options = serpapi_tool.search_cheapest_dates(
            origin_iata, dest_iata, duration, month_str
        )
    except serpapi_tool.SearchLimitReached as e:
        console.print(f"  [red]✖ {e}[/red]")
        console.print("  Falling back to manual date entry.\n")
        return _ask_dates_manually()
    except serpapi_tool.SerpApiError as e:
        console.print(f"  [yellow]⚠ SerpApi error:[/yellow] {e}")
        console.print("  Falling back to manual date entry.\n")
        return _ask_dates_manually()

    if not options:
        console.print("  [yellow]No results found for this route/month.[/yellow]")
        console.print("  Please enter dates manually.\n")
        return _ask_dates_manually()

    # Show updated budget after the searches
    usage_after = serpapi_tool.get_usage()
    calls_used  = usage_after["count"] - usage["count"]

    table = Table(
        title=f"Cheapest dates  ·  {origin_iata} → {dest_iata}  ·  {month_str}",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("#",            style="cyan",       width=3, justify="right")
    table.add_column("Departure",    style="white")
    table.add_column("Return",       style="white")
    table.add_column("Airline",      style="dim white")
    table.add_column("Est. price",   style="bold green", justify="right")

    for i, opt in enumerate(options, 1):
        table.add_row(
            str(i),
            opt["departureDate"],
            opt["returnDate"],
            opt.get("airline", "—"),
            f"€{opt['price_eur']:.0f}",
        )

    console.print(table)
    console.print(
        f"  [dim]Used {calls_used} search(es). "
        f"Budget: {usage_after['count']}/{serpapi_tool.SEARCH_LIMIT} "
        f"({serpapi_tool.SEARCH_LIMIT - usage_after['count']} remaining).[/dim]\n"
    )

    choice = IntPrompt.ask(f"  Choose option", default=1)
    choice = max(1, min(choice, len(options)))
    selected = options[choice - 1]

    console.print(
        f"  [green]✓[/green] Selected: "
        f"{selected['departureDate']} → {selected['returnDate']}  "
        f"(est. €{selected['price_eur']:.0f})\n"
    )
    return selected["departureDate"], selected["returnDate"]


# ── Trip details collection ────────────────────────────────────────────────────

def _collect_trip_details() -> dict:
    from tools import serpapi_tool

    console.print("\n[bold]Tell me about your trip[/bold]\n")

    departure   = Prompt.ask("  Departure city").strip()
    destination = Prompt.ask("  Destination city").strip()

    console.print()
    adults       = IntPrompt.ask("  Number of adults", default=1)
    num_children = IntPrompt.ask("  Number of children", default=0)
    children: list[int] = []
    for i in range(num_children):
        age = IntPrompt.ask(f"    Age of child {i + 1}")
        children.append(age)

    # ── Date selection ────────────────────────────────────────────────────────
    console.print()
    if serpapi_tool.is_configured():
        usage     = serpapi_tool.get_usage()
        remaining = serpapi_tool.SEARCH_LIMIT - usage["count"]
        console.print(
            f"  [cyan]Google Flights connected[/cyan]  "
            f"[dim]({usage['count']}/{serpapi_tool.SEARCH_LIMIT} searches used this month, "
            f"{remaining} remaining)[/dim]"
        )
        use_flexible = Confirm.ask(
            "  Find the cheapest travel dates for you?",
            default=True,
        )
        if use_flexible:
            stay_nights = IntPrompt.ask("  How many nights will you stay?", default=7)
            check_in, check_out = _pick_cheapest_dates(departure, destination, stay_nights)
        else:
            check_in, check_out = _ask_dates_manually()
    else:
        check_in, check_out = _ask_dates_manually()

    # ── Dietary ───────────────────────────────────────────────────────────────
    console.print()
    console.print("  Dietary preference:")
    console.print("    [cyan]1[/cyan] Halal")
    console.print("    [cyan]2[/cyan] Vegetarian")
    console.print("    [cyan]3[/cyan] Vegan")
    console.print("    [cyan]4[/cyan] None (show all)")
    diet_choice = Prompt.ask("  Choose", choices=["1", "2", "3", "4"], default="4")
    dietary_map = {"1": "halal", "2": "vegetarian", "3": "vegan", "4": "none"}
    dietary     = dietary_map[diet_choice]

    return {
        "departure":   departure,
        "destination": destination,
        "check_in":    check_in,
        "check_out":   check_out,
        "adults":      adults,
        "children":    children,
        "dietary":     dietary,
    }


# ── Entry point ────────────────────────────────────────────────────────────────

def main():
    from utils.display import print_welcome
    from orchestrator import TravelOrchestrator

    print_welcome()

    details = _collect_trip_details()

    console.print()
    console.print(
        f"  [dim]Departure:[/dim]   {details['departure']}\n"
        f"  [dim]Destination:[/dim] {details['destination']}\n"
        f"  [dim]Dates:[/dim]       {details['check_in']} → {details['check_out']}\n"
        f"  [dim]Adults:[/dim]      {details['adults']}\n"
        f"  [dim]Children:[/dim]    {details['children'] or 'none'}\n"
        f"  [dim]Dietary:[/dim]     {details['dietary']}\n"
    )

    if not Confirm.ask("  Start planning?", default=True):
        console.print("  Cancelled.")
        return

    orchestrator = TravelOrchestrator()
    orchestrator.plan(
        departure=details["departure"],
        destination=details["destination"],
        check_in=details["check_in"],
        check_out=details["check_out"],
        adults=details["adults"],
        children=details["children"],
        dietary=details["dietary"],
    )


if __name__ == "__main__":
    main()
