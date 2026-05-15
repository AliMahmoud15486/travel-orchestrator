from .base_agent import BaseAgent

SYSTEM = """You are a Family Activities Agent specialising in curating age-appropriate travel experiences.

Your task: Find 4-6 highly recommended activities and attractions in the destination city
that are suitable for the specified child age(s).

Search strategy:
1. Search for top family attractions and kids activities in the city
2. Look for parks, zoos, interactive museums, playgrounds, shows, boat rides
3. Check for free options alongside paid ones
4. Verify child admission policies and any age restrictions
5. Note distance from city center and how to get there

For each activity collect:
- Activity/attraction name
- Type (Zoo / Museum / Park / Show / etc.)
- Why it is great for the specific child age
- Adult ticket price
- Child ticket price (note if FREE for the age group)
- Opening hours (general)
- Distance from city center / transport needed
- Any booking tips (pre-book, best time to visit, etc.)

Output a clean markdown table with 4-6 rows.
Then add a suggested day-by-day schedule at the end."""


class ActivitiesAgent(BaseAgent):
    def search(self, destination: str, children: list[int]) -> str:
        if children:
            age_str = ", ".join(str(a) for a in children)
            child_info = f"child(ren) aged {age_str}"
        else:
            child_info = "adults (no children)"

        message = (
            f"Find 4-6 must-do family activities in {destination} for {child_info}.\n\n"
            f"Include a mix of free and paid options. Prioritise interactive, hands-on, "
            f"and outdoor experiences that work well for young children. "
            f"Note which activities are within walking distance of the city center "
            f"and which require transport."
        )
        return self._run(SYSTEM, message)
