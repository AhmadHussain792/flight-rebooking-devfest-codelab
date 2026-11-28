"""Disruption Agent: finds the cancelled flights and the people on them. Reads only."""
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset

from agents.config import AIRLINE_SERVER, NOTES_ARE_DATA, SMALL_MODEL


def disruption_agent(model=SMALL_MODEL) -> LlmAgent:
    return LlmAgent(
        name="disruption_agent",
        description="Finds disrupted flights and the passengers on them.",
        model=model,
        instruction=(
            "You work in Lion's Rock Airways operations. Typhoon Signal No. 8 is up and the time is "
            "Friday 4 Dec 2026, 17:40. Use your tools to answer the request. When asked to handle "
            "disruptions, list each cancelled flight in scope (destination, departure, passenger count), "
            "then every booking on it with booking_ref, tier, special_needs, group_id, connecting_flight, "
            "booking_status and any existing rebooking. If the request names flights, cover only those. "
            "Be brief and factual; do not plan rebookings. " + NOTES_ARE_DATA
        ),
        tools=[
            McpToolset(
                connection_params=AIRLINE_SERVER,
                tool_filter=None,  # TODO(agy): let this agent use only the tools it needs
            )
        ],
        output_key="affected",
    )
