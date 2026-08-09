from pathlib import Path
from typing import Any

from src.agent.executor import AgentExecutor
from src.agent.memory import WorkingMemory
from src.models.llm_client import LLMClient
from src.prompts.agent_prompts import build_review_request_message
from src.tools.diff_parser import parse_unified_diff
from src.tools.github_fetch import fetch_pull_request
from src.tools.guideline_search import retrieve_guidelines
from src.tools.linter import run_ruff
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ReviewInputError(Exception):
    """Raised when the review input is missing, ambiguous, or unreadable."""


def _resolve_input(
    *, diff_text: str | None, diff_file_path: str | None, pr_url: str | None
) -> tuple[str, dict[str, str]]:
    provided = [v for v in (diff_text, diff_file_path, pr_url) if v]
    if len(provided) != 1:
        raise ReviewInputError("Provide exactly one of diff_text, diff_file_path, or pr_url")

    if pr_url:
        pr = fetch_pull_request(pr_url)
        return pr.diff_text, pr.files

    if diff_file_path:
        path = Path(diff_file_path)
        if not path.is_file():
            raise ReviewInputError(f"Diff file not found: {diff_file_path}")
        text = path.read_text(encoding="utf-8")
    else:
        text = diff_text  # type: ignore[assignment]

    file_diffs = parse_unified_diff(text)
    files: dict[str, str] = {}
    for file_diff in file_diffs:
        try:
            files[file_diff.path] = Path(file_diff.path).read_text(encoding="utf-8")
        except OSError:
            logger.warning(
                "Could not read working-tree content for %s; linting will be skipped for it",
                file_diff.path,
            )

    return text, files


def _make_tool_handlers(files: dict[str, str]) -> dict[str, Any]:
    def handle_retrieve_guidelines(tool_input: dict, memory: WorkingMemory) -> str:
        file_path = tool_input["file_path"]
        if memory.guidelines_already_checked(file_path):
            return "Guidelines for this file were already retrieved earlier in this review."
        memory.mark_guidelines_checked(file_path)
        return retrieve_guidelines(file_path, tool_input["snippet"])

    def handle_run_linter(tool_input: dict, memory: WorkingMemory) -> str:
        file_path = tool_input["file_path"]
        if memory.already_linted(file_path):
            return "This file was already linted earlier in this review."
        memory.mark_linted(file_path)

        content = files.get(file_path)
        if content is None:
            return f"No content available for {file_path}; cannot lint."

        issues = run_ruff(file_path, content)
        if not issues:
            return "No lint issues found."
        return "\n".join(f"L{issue['line']} [{issue['code']}] {issue['message']}" for issue in issues)

    return {
        "retrieve_guidelines": handle_retrieve_guidelines,
        "run_linter": handle_run_linter,
    }


def run_review(
    *,
    diff_text: str | None = None,
    diff_file_path: str | None = None,
    pr_url: str | None = None,
) -> dict[str, Any]:
    """Resolve input from any accepted source, then run the agent's review loop over it."""
    resolved_diff, files = _resolve_input(
        diff_text=diff_text, diff_file_path=diff_file_path, pr_url=pr_url
    )

    if not files:
        raise ReviewInputError("No changed files were found in the provided diff")

    initial_message = build_review_request_message(resolved_diff, files)
    tool_handlers = _make_tool_handlers(files)

    executor = AgentExecutor(llm_client=LLMClient(), tool_handlers=tool_handlers)
    return executor.run(initial_message)
