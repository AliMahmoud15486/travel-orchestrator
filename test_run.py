"""
Non-interactive test: Berlin → Prague, May 8-10 2026, 1 adult + child age 5, Halal
"""
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(__file__))

from utils.display import print_welcome
from orchestrator import TravelOrchestrator

print_welcome()

orchestrator = TravelOrchestrator()
orchestrator.plan(
    departure="Berlin",
    destination="Prague",
    check_in="2026-05-08",
    check_out="2026-05-10",
    adults=1,
    children=[5],
    dietary="halal",
)
