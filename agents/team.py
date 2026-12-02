"""The airline team as one ADK Workflow: Disruption -> Planner -> Policy Check -> Executor.

A failed Policy Check sends the plan back to the Planner, at most twice.
"""
from google.adk import Workflow

from agents.config import SMALL_MODEL, STRONG_MODEL, with_retry
from agents.disruption import disruption_agent
from agents.executor import executor_agent
from agents.planner import planner_agent
from agents.policy_check import policy_check


def airline_team(small=SMALL_MODEL, strong=STRONG_MODEL) -> Workflow:
    disruption = disruption_agent(with_retry(small))
    planner = planner_agent(with_retry(strong))
    executor = executor_agent(with_retry(small))
    return Workflow(
        name="airline_team",
        description="Handles a typhoon disruption end to end, with a person approving every rebooking.",
        edges=[
            ("START", disruption, planner, policy_check),
            (policy_check, {"pass": executor, "retry": planner}),
        ],
    )
