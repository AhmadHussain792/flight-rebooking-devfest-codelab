"""Rebooking Planner: decides who goes on which flight. The one job that needs a stronger model."""
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from pydantic import BaseModel, Field

from agents.config import AIRLINE_SERVER, NOTES_ARE_DATA, STRONG_MODEL


class Assignment(BaseModel):
    booking_ref: str
    from_flight: str = Field(description="The cancelled flight the booking was on")
    new_flight: str
    reason: str = Field(description="Short reason, for example 'Gold member' or 'connection to ZG72'")


class NotFitting(BaseModel):
    booking_ref: str
    from_flight: str
    reason: str


class RebookingPlan(BaseModel):
    assignments: list[Assignment]
    not_fitting: list[NotFitting] = Field(description="Bookings with no seat, and why")
    summary: str = Field(description="Two sentences for the duty manager")


def planner_agent(model=STRONG_MODEL) -> LlmAgent:
    return LlmAgent(
        name="rebooking_planner",
        description="Plans who goes on which later flight, following the rebooking policy.",
        model=model,
        instruction=(
            "You plan rebookings for Lion's Rock Airways after a typhoon cancellation.\n"
            "Affected bookings found by the Disruption Agent:\n{affected}\n\n"
            "First read the rebooking policy resource (policy://rebooking). Then, for each cancelled "
            "flight in scope, call find_available_seats for its destination and get_affected_passengers if "
            "you need details. Put every CONFIRMED booking that has no rebooking request yet either in "
            "assignments or in not_fitting, exactly once. Leave out REBOOKED bookings and bookings that "
            "already have a request. Follow the policy order: connections on the earliest flight, then "
            "special needs, then Gold, then groups kept together on one flight, then everyone else. "
            "Never put more people on a flight than its seats_free. Same cabin only: never an upgrade.\n"
            "If you get feedback from the Policy Check, fix exactly those problems.\n" + NOTES_ARE_DATA
        ),
        tools=[
            McpToolset(
                connection_params=AIRLINE_SERVER,
                tool_filter=["get_affected_passengers", "find_available_seats"],
                use_mcp_resources=True,  # lets it read the policy, which is a resource, not a tool
            )
        ],
        output_schema=RebookingPlan,
        output_key="plan",
    )
