import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

from agents.transportation_agent import TransportationAgent
from agents.accommodation_agent import AccommodationAgent
from agents.activities_agent import ActivitiesAgent
from agents.dining_agent import DiningAgent
from utils.display import (
    console,
    print_dispatching,
    print_agent_done,
    print_section,
    print_summary_header,
    print_error,
    print_done,
)

SYNTHESIS_SYSTEM = """You are a Master Travel Agent Orchestrator. You have received findings from four
specialized sub-agents. Your job is to write a concise executive summary (3-5 sentences) that:
- Highlights the best overall value picks across transport, accommodation, activities, and dining
- Notes any trade-offs or important caveats the traveler should be aware of
- Ends with a warm, practical closing tip

Keep it conversational, not list-like. This goes above the detailed sections."""


class TravelOrchestrator:

    def plan(
        self,
        departure: str,
        destination: str,
        check_in: str,
        check_out: str,
        adults: int,
        children: list[int],
        dietary: str,
    ) -> None:
        dates = f"{check_in} → {check_out}"
        child_desc = (
            f"{len(children)} child(ren) aged {', '.join(str(a) for a in children)}"
            if children
            else "adults only"
        )
        travelers = f"{adults} adult(s), {child_desc}"

        print_dispatching(
            [
                "Transportation Agent  (flights · trains · buses)",
                "Accommodation Agent   (city center hotels · 3-4★ · rated 7+)",
                f"Activities Agent      (family-friendly · {child_desc})",
                f"Dining Agent          ({dietary} restaurants · 4.0+ · 100+ reviews)",
            ]
        )

        tasks = {
            "transportation": lambda: TransportationAgent().search(
                departure, destination, dates, adults, children
            ),
            "accommodation": lambda: AccommodationAgent().search(
                destination, check_in, check_out, adults, children
            ),
            "activities": lambda: ActivitiesAgent().search(destination, children),
            "dining": lambda: DiningAgent().search(destination, dietary),
        }

        results: dict[str, str] = {}
        errors: dict[str, str] = {}

        with ThreadPoolExecutor(max_workers=4) as executor:
            future_map = {executor.submit(fn): name for name, fn in tasks.items()}
            for future in as_completed(future_map):
                name = future_map[future]
                try:
                    results[name] = future.result()
                    print_agent_done(name.title() + " Agent")
                except Exception as e:
                    msg = str(e)
                    errors[name] = msg
                    print_error(name.title() + " Agent", msg)

        # Synthesise a short executive summary (only if we have results)
        summary = (
            self._synthesise(results, departure, destination, dates, travelers, dietary)
            if results
            else ""
        )

        # Display
        print_summary_header(departure, destination, dates, travelers)
        if summary:
            console.print(f"\n{summary}")

        for section in ("transportation", "accommodation", "activities", "dining"):
            if section in results:
                print_section(section, results[section])
            elif section in errors:
                print_section(section, f"*Agent encountered an error: {errors[section]}*")

        print_done()

    def _synthesise(
        self,
        results: dict[str, str],
        departure: str,
        destination: str,
        dates: str,
        travelers: str,
        dietary: str,
    ) -> str:
        if not results:
            return ""
        try:
            combined = "\n\n".join(
                f"### {k.upper()}\n{v}" for k, v in results.items()
            )
            prompt = (
                f"Trip: {departure} → {destination} | {dates} | {travelers} | Dietary: {dietary}\n\n"
                f"Agent findings:\n\n{combined}"
            )
            proc = subprocess.run(
                [
                    "claude", "-p", prompt,
                    "--system-prompt", SYNTHESIS_SYSTEM,
                    "--no-session-persistence",
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode != 0:
                return f"*(Summary unavailable: {proc.stderr.strip()})*"
            return proc.stdout.strip()
        except Exception as e:
            return f"*(Summary unavailable: {e})*"
