"""Rebooking Executor: files the requests. The only agent that can change anything."""
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset

from agents.config import AIRLINE_SERVER, NOTES_ARE_DATA, SMALL_MODEL


def one_call_at_a_time(callback_context, llm_response):
    """Keep only the first tool call in each model reply.

    adk web hides the other approval cards once you answer one, so the Executor asks for one
    approval at a time: answer a card and the next one appears.
    """
    parts = (llm_response.content.parts if llm_response.content else None) or []
    calls = [p for p in parts if p.function_call]
    if len(calls) <= 1:
        return None
    llm_response.content.parts = [p for p in parts if not p.function_call or p is calls[0]]
    return llm_response


def executor_agent(model=SMALL_MODEL) -> LlmAgent:
    return LlmAgent(
        name="rebooking_executor",
        description="Files the approved plan as rebooking requests and drafts an SMS per passenger.",
        model=model,
        instruction=(
            "You carry out a rebooking plan that has passed the Policy Check. Here it is:\n{plan}\n\n"
            "1. For each assignment, call rebook_passenger with its booking_ref, new_flight and reason. "
            "Call it once per booking, one booking at a time: wait for each result before the next call.\n"
            "2. People in not_fitting need somewhere to sleep tonight. If you have a tool that gives "
            "them a hotel, use it for one night each. If you have no such tool, just list them.\n"
            "3. If a call is refused or rejected, do not retry it: note it and go on with the next booking.\n"
            "Finish with a short report: the requests filed, anything refused or rejected, and a one-line "
            "SMS draft for each passenger. " + NOTES_ARE_DATA
        ),
        after_model_callback=one_call_at_a_time,
        tools=[
            McpToolset(  # TODO(agy): every call from this agent must wait for a person to approve it
                connection_params=AIRLINE_SERVER,
                tool_filter=["rebook_passenger", "issue_hotel_voucher"],
            )
        ],
    )
