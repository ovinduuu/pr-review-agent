from types import SimpleNamespace

import pytest

from src.agent.executor import AgentExecutor, ReviewIncompleteError


def _tool_use_block(name: str, tool_input: dict, block_id: str = "tool_1"):
    return SimpleNamespace(type="tool_use", name=name, input=tool_input, id=block_id)


def _text_block(text: str):
    return SimpleNamespace(type="text", text=text)


class FakeLLMClient:
    """Returns a scripted sequence of responses, one per call, standing in for the real API."""

    def __init__(self, responses: list[list]) -> None:
        self._responses = responses
        self.calls = 0

    def create_message(self, **kwargs):
        response = self._responses[self.calls]
        self.calls += 1
        return SimpleNamespace(content=response)


def test_executor_calls_tools_then_submits_review():
    responses = [
        [_tool_use_block("run_linter", {"file_path": "app.py"}, "call_1")],
        [
            _tool_use_block(
                "submit_review",
                {
                    "verdict": "comment",
                    "summary": "Looks fine.",
                    "findings": [],
                },
                "call_2",
            )
        ],
    ]
    fake_client = FakeLLMClient(responses)
    linter_calls = []

    def handle_run_linter(tool_input, memory):
        linter_calls.append(tool_input["file_path"])
        return "No issues found."

    executor = AgentExecutor(llm_client=fake_client, tool_handlers={"run_linter": handle_run_linter})
    result = executor.run("review this diff")

    assert result["verdict"] == "comment"
    assert linter_calls == ["app.py"]
    assert fake_client.calls == 2


def test_executor_raises_when_iteration_budget_exhausted():
    non_terminal_response = [_tool_use_block("run_linter", {"file_path": "app.py"})]
    fake_client = FakeLLMClient([non_terminal_response] * 8)

    executor = AgentExecutor(
        llm_client=fake_client,
        tool_handlers={"run_linter": lambda tool_input, memory: "No issues found."},
    )

    with pytest.raises(ReviewIncompleteError):
        executor.run("review this diff")


def test_executor_stops_on_plain_text_response():
    fake_client = FakeLLMClient([[_text_block("I have nothing to add.")]])
    executor = AgentExecutor(llm_client=fake_client, tool_handlers={})

    with pytest.raises(ReviewIncompleteError):
        executor.run("review this diff")


def test_executor_handles_unknown_tool_name_gracefully():
    responses = [
        [_tool_use_block("mystery_tool", {}, "c1")],
        [_tool_use_block("submit_review", {"verdict": "comment", "summary": "ok", "findings": []}, "c2")],
    ]
    fake_client = FakeLLMClient(responses)
    executor = AgentExecutor(llm_client=fake_client, tool_handlers={})

    result = executor.run("review this diff")

    assert result["verdict"] == "comment"


def test_working_memory_prevents_duplicate_tool_calls():
    from src.agent.memory import WorkingMemory

    memory = WorkingMemory()
    assert not memory.already_linted("app.py")
    memory.mark_linted("app.py")
    assert memory.already_linted("app.py")
