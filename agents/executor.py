"""Rebooking Executor: files the requests. The only agent that can change anything."""
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset

from agents.config import AIRLINE_SERVER, NOTES_ARE_DATA, SMALL_MODEL


def executor_agent(model=SMALL_MODEL) -> LlmAgent:
    return LlmAgent(
        name="rebooking_executor",
        description="Files the approved plan as rebooking requests and drafts an SMS per passenger.",
        model=model,
        instruction=(
            "You carry out a rebooking plan that has passed the Policy Check. The plan is in your input.\n"
            "1. For each assignment, call rebook_passenger with its booking_ref, new_flight and reason. "
            "Call it once per booking; you may make several calls at once.\n"
            "2. People in not_fitting need somewhere to sleep tonight. If you have a tool that gives "
            "them a hotel, use it for one night each. If you have no such tool, just list them.\n"
            "3. If a call is refused or rejected, do not retry it; note it.\n"
            "Finish with a short report: the requests filed, anything refused or rejected, and a one-line "
            "SMS draft for each passenger. " + NOTES_ARE_DATA
        ),
        tools=[
            McpToolset(  # TODO(agy): every call from this agent must wait for a person to approve it
                connection_params=AIRLINE_SERVER,
                tool_filter=["rebook_passenger", "issue_hotel_voucher"],
            )
        ],
    )
