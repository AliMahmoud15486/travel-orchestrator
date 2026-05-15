from __future__ import annotations

import subprocess

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

MAX_SEARCH_RESULTS = 6


class BaseAgent:
    def _search(self, query: str) -> str:
        try:
            results = list(DDGS().text(query, max_results=MAX_SEARCH_RESULTS))
            if not results:
                return "No results found for this query."
            parts = []
            for r in results:
                parts.append(
                    f"Title: {r.get('title', '')}\n"
                    f"URL: {r.get('href', '')}\n"
                    f"Content: {r.get('body', '')}"
                )
            return "\n\n---\n\n".join(parts)
        except Exception as e:
            return f"Search error: {e}"

    def _gather_research(self, queries: list[str]) -> str:
        separator = "\n\n" + "─" * 50 + "\n\n"
        sections = []
        for q in queries:
            result = self._search(q)
            sections.append(f"**Search:** {q}\n\n{result}")
        return separator.join(sections)

    def _run(self, system: str, user_message: str, search_queries: list[str] | None = None) -> str:
        if search_queries is None:
            first_line = user_message.split("\n")[0].strip()
            search_queries = [first_line, first_line + " 2025", first_line + " reviews prices"]

        research = self._gather_research(search_queries)
        enriched = (
            f"{user_message}\n\n"
            f"## Pre-gathered Web Research\n\n"
            f"The following search results have already been collected. "
            f"Use them to complete the task above.\n\n"
            f"{research}"
        )

        proc = subprocess.run(
            [
                "claude", "-p", enriched,
                "--system-prompt", system,
                "--no-session-persistence",
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or "claude exited with non-zero status")
        return proc.stdout.strip()
