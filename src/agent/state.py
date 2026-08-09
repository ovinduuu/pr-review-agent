from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCallRecord:
    tool_name: str
    tool_input: dict[str, Any]
    result_summary: str


@dataclass
class AgentState:
    messages: list[dict[str, Any]] = field(default_factory=list)
    iterations: int = 0
    tool_calls: list[ToolCallRecord] = field(default_factory=list)

    def record_tool_call(self, tool_name: str, tool_input: dict[str, Any], result: str) -> None:
        self.tool_calls.append(ToolCallRecord(tool_name, tool_input, result[:200]))
