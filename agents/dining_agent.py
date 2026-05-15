from .base_agent import BaseAgent

HALAL_SYSTEM = """You are a Halal Dining Agent operating in three strict phases:

PHASE 1 — Restaurant Discovery:
Search broadly for highly-rated restaurants in the destination city matching the dietary preference.
Use multiple searches across Google, TripAdvisor, Yelp, and specialist food guides.

PHASE 2 — Dietary Verification:
For each candidate restaurant, verify the dietary claim:
- Halal: Look for "Halal certificate", "Zabiha meat", "Halal beef/chicken confirmed", prayer facilities
- Vegetarian/Vegan: Confirm dedicated menu sections and kitchen practices
- Do NOT assume — only include restaurants with explicit confirmation

PHASE 3 — Quality Control:
Filter the verified list to only include restaurants with:
- Rating of 4.0 or higher (Google Maps or TripAdvisor)
- At least 100 reviews
- Currently open / operating

For each restaurant collect:
- Name
- Cuisine type
- Rating + platform (e.g. "Google 4.5")
- Number of reviews
- Dietary verification evidence (how it was confirmed)
- Address / neighbourhood
- Price range (€/person estimate)
- Brief description of must-try dishes

Output a clean markdown table with 4-5 restaurants.
Be transparent: if a restaurant looks good but verification is uncertain, note it separately
as "Requires personal verification" rather than including it in the main list."""

GENERAL_SYSTEM = """You are a Dining Agent specialising in finding the best local restaurants.

Your task: Find 4-5 highly-rated restaurants in the destination city.

Search strategy:
1. Search TripAdvisor, Google Maps, Yelp for top-rated restaurants
2. Look for a variety of cuisine types
3. Prioritise restaurants suitable for families with children
4. Verify ratings and review counts

For each restaurant collect:
- Name
- Cuisine type
- Rating + platform
- Number of reviews
- Address / neighbourhood
- Price range (€/person estimate)
- Family-friendly notes
- Brief description

Output a clean markdown table with 4-5 restaurants ranked by rating."""


class DiningAgent(BaseAgent):
    def search(self, destination: str, dietary_preference: str) -> str:
        pref = dietary_preference.strip().lower()

        if pref == "halal":
            system = HALAL_SYSTEM
            message = (
                f"Find 4-5 verified Halal restaurants in {destination}.\n\n"
                f"Run Phase 1 (discovery), Phase 2 (Halal verification), and Phase 3 (quality control). "
                f"Only include restaurants with CONFIRMED Halal status, rating 4.0+, and 100+ reviews. "
                f"Be strict — if Halal status is not clearly confirmed, exclude the restaurant."
            )
        elif pref in ("vegetarian", "vegan"):
            system = GENERAL_SYSTEM.replace("best local restaurants", f"best {pref} restaurants")
            message = (
                f"Find 4-5 highly-rated {pref} restaurants in {destination}.\n\n"
                f"Only include restaurants with clearly {pref} menus, rating 4.0+, and 100+ reviews."
            )
        else:
            system = GENERAL_SYSTEM
            message = (
                f"Find 4-5 of the best, most highly-rated restaurants in {destination}.\n\n"
                f"Include a variety of cuisines. Prioritise family-friendly options with rating 4.0+ "
                f"and 100+ reviews."
            )

        return self._run(system, message)
