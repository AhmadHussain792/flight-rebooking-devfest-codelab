"""A scripted stand-in for Gemini, so the workflow can be tested offline and for free."""
from __future__ import annotations

import json
import uuid
from typing import Any

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import PrivateAttr


class ScriptedLlm(BaseLlm):
    """Plays back one scripted step per model call.

    Steps: ("call", [(tool, args), ...]) | ("text", str) | ("plan", dict).
    Records the tool names it was offered on each call in `offered`.
    """

    model: str = "scripted"
    _steps: list = PrivateAttr(default_factory=list)
    offered: list = []
    requests: list = []

    def __init__(self, steps: list, **kw: Any):
        super().__init__(**kw)
        self._steps = list(steps)
        self.offered = []
        self.requests = []

    async def generate_content_async(self, llm_request, stream: bool = False):
        self.offered.append(sorted(llm_request.tools_dict))
        self.requests.append(llm_request)
        if not self._steps:
            raise AssertionError(f"{self.model}: no scripted step left")
        kind, value = self._steps.pop(0)
        if kind == "plan":
            if "set_model_response" in llm_request.tools_dict:
                kind, value = "call", [("set_model_response", value)]
            else:
                kind, value = "text", json.dumps(value)
        if kind == "call":
            parts = [types.Part(function_call=types.FunctionCall(id=f"fc-{uuid.uuid4().hex[:8]}", name=n, args=a))
                     for n, a in value]
        else:
            parts = [types.Part(text=value)]
        yield LlmResponse(content=types.Content(role="model", parts=parts),
                          usage_metadata=types.GenerateContentResponseUsageMetadata(
                              prompt_token_count=100, candidates_token_count=20, total_token_count=120))
