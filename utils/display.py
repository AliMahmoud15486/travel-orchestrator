from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.rule import Rule
from rich.spinner import Spinner
from rich.live import Live
from rich.text import Text

console = Console()

SECTION_STYLES = {
    "transportation": ("blue", "🚆 Transportation"),
    "accommodation": ("green", "🏨 Accommodation"),
    "activities": ("yellow", "🎠 Family Activities"),
    "dining": ("red", "🍽  Dining"),
}


def print_welcome():
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]Multi-Agent Travel Orchestrator[/bold cyan]\n"
            "[dim]Powered by Claude · Family-friendly · Budget-conscious[/dim]",
            border_style="cyan",
            padding=(1, 4),
        )
    )
    console.print()


def print_dispatching(agents: list[str]):
    console.print(Rule("[bold]Dispatching Sub-Agents[/bold]", style="dim"))
    for agent in agents:
        console.print(f"  [cyan]▶[/cyan] {agent}")
    console.print()


def print_agent_done(agent_name: str):
    console.print(f"  [green]✓[/green] {agent_name} complete")


def print_section(key: str, content: str):
    color, title = SECTION_STYLES.get(key, ("white", key.title()))
    console.print()
    console.print(Rule(f"[bold {color}]{title}[/bold {color}]", style=color))
    console.print(Markdown(content))


def print_summary_header(departure: str, destination: str, dates: str, travelers: str):
    console.print()
    console.print(Rule("[bold]Your Complete Travel Plan[/bold]", style="cyan"))
    console.print(
        f"  [bold]Route:[/bold]     {departure} → {destination}\n"
        f"  [bold]Dates:[/bold]     {dates}\n"
        f"  [bold]Travelers:[/bold] {travelers}"
    )


def print_error(agent_name: str, error: str):
    console.print(f"  [red]✗[/red] {agent_name} failed: [dim]{error}[/dim]")


def print_done():
    console.print()
    console.print(
        Panel(
            "[bold green]Trip planning complete![/bold green]\n"
            "[dim]Prices and availability are indicative — always verify on the "
            "booking platforms before purchasing.[/dim]",
            border_style="green",
            padding=(0, 2),
        )
    )
    console.print()
