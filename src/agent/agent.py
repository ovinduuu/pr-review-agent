from src.prompts.system_prompts import REVIEW_SYSTEM_PROMPT

RETRIEVE_GUIDELINES_TOOL = {
    "name": "retrieve_guidelines",
    "description": (
        "Retrieve relevant guideline passages for a given file path and code "
        "snippet from the internal guideline knowledge base."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "file_path": {"type": "string"},
            "snippet": {
                "type": "string",
                "description": "The code snippet or hunk to find relevant guidelines for.",
            },
        },
        "required": ["file_path", "snippet"],
    },
}

RUN_LINTER_TOOL = {
    "name": "run_linter",
    "description": "Run static analysis (ruff) on a changed file and return structured lint issues.",
    "input_schema": {
        "type": "object",
        "properties": {
            "file_path": {"type": "string"},
        },
        "required": ["file_path"],
    },
}

SUBMIT_REVIEW_TOOL = {
    "name": "submit_review",
    "description": (
        "Submit the final structured code review. Call this exactly once, after "
        "gathering enough evidence via retrieve_guidelines and/or run_linter."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "verdict": {
                "type": "string",
                "enum": ["approve", "request_changes", "comment"],
            },
            "summary": {"type": "string"},
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "file": {"type": "string"},
                        "line_start": {"type": "integer"},
                        "line_end": {"type": "integer"},
                        "severity": {
                            "type": "string",
                            "enum": ["blocker", "warning", "suggestion"],
                        },
                        "category": {
                            "type": "string",
                            "enum": ["correctness", "security", "style", "maintainability"],
                        },
                        "message": {"type": "string"},
                        "suggested_fix": {"type": ["string", "null"]},
                    },
                    "required": [
                        "file",
                        "line_start",
                        "line_end",
                        "severity",
                        "category",
                        "message",
                    ],
                },
            },
        },
        "required": ["verdict", "summary", "findings"],
    },
}

AGENT_TOOLS = [RETRIEVE_GUIDELINES_TOOL, RUN_LINTER_TOOL, SUBMIT_REVIEW_TOOL]


def build_system_prompt() -> str:
    return REVIEW_SYSTEM_PROMPT
