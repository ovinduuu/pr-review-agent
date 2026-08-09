from collections.abc import Callable
from typing import Any

from src.agent.agent import AGENT_TOOLS, build_system_prompt
from src.agent.memory import WorkingMemory
from src.agent.state import AgentState
from src.models.llm_client import LLMClient
from src.utils.logger import get_logger

logger = get_logger(__name__)

MAX_ITERATIONS = 8

ToolHandler = Callable[[dict[str, Any], WorkingMemory], str]


class ReviewIncompleteError(Exception):
    """Raised when the agent exhausts its iteration budget without submitting a review."""


class AgentExecutor:
    def __init__(self, llm_client: LLMClient, tool_handlers: dict[str, ToolHandler]) -> None:
        self._llm_client = llm_client
        self._tool_handlers = tool_handlers

    def run(self, initial_user_message: str) -> dict[str, Any]:
        state = AgentState(messages=[{"role": "user", "content": initial_user_message}])
        memory = WorkingMemory()
        system_prompt = build_system_prompt()

        while state.iterations < MAX_ITERATIONS:
            state.iterations += 1
            response = self._llm_client.create_message(
                system=system_prompt,
                messages=state.messages,
                tools=AGENT_TOOLS,
            )

            state.messages.append({"role": "assistant", "content": response.content})

            tool_use_blocks = [block for block in response.content if block.type == "tool_use"]

            if not tool_use_blocks:
                logger.warning("Agent responded without a tool call on iteration %s", state.iterations)
                break

            submit_block = next((b for b in tool_use_blocks if b.name == "submit_review"), None)
            if submit_block is not None:
                logger.info(
                    "Review submitted after %s iteration(s), %s tool call(s)",
                    state.iterations,
                    len(state.tool_calls),
                )
                return submit_block.input

            tool_results = []
            for block in tool_use_blocks:
                handler = self._tool_handlers.get(block.name)
                result = f"Unknown tool: {block.name}" if handler is None else handler(block.input, memory)
                state.record_tool_call(block.name, block.input, result)
                logger.info("Tool call: %s(%s)", block.name, block.input)
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result}
                )

            state.messages.append({"role": "user", "content": tool_results})

        raise ReviewIncompleteError(f"Agent did not submit a review within {MAX_ITERATIONS} iterations")
