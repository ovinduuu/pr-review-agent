# PR Review Agent

An autonomous code review agent that analyzes pull request diffs against a team's guideline knowledge base and static analysis output, then produces a structured, prioritized review.

> **Status:** under active development. See [Implementation Progress](#implementation-progress) for what's built so far.

## Problem Statement

Small engineering teams and open-source maintainers rarely have the bandwidth for consistent code review against internal style, security, and maintainability guidelines. Reviews end up inconsistent, guideline knowledge lives in people's heads, and low-signal nitpicks compete with real issues for attention.

This agent reads a diff, decides for itself which files need guideline lookups and which need static analysis, and produces a structured review — file, line, severity, category, rationale, suggested fix — with an overall verdict.

## Features

- Accepts a diff as raw text, a local diff file, or a GitHub PR URL
- Retrieval-grounded guideline checks (not hardcoded rules) via a vector-searchable knowledge base
- Real static analysis (`ruff`) as corroborating evidence
- An actual tool-calling agent loop — the model decides which files need which checks, not a fixed pipeline
- Structured, schema-enforced output (findings + verdict), not free-form text
- REST API and CLI interfaces

## Architecture

```mermaid
flowchart TD
    A[CLI / API input] -->|diff text, file, or PR URL| B[Input normalization]
    B --> C[Agent loop]
    C -->|retrieve_guidelines| D[Guideline knowledge base]
    C -->|run_linter| E[ruff static analysis]
    D --> C
    E --> C
    C -->|submit_review| F[Structured findings + verdict]
    F --> G[API response / CLI report]
```

## Agent Workflow

1. **Normalize input** — resolve a local diff or GitHub PR URL into a unified diff plus the touched files' contents. Deterministic, not agent-driven.
2. **Reasoning loop** — the agent receives the diff and, per file, decides whether to retrieve relevant guidelines, run the linter, both, or neither (e.g. it skips linting a markdown-only change).
3. **Tool execution** — `retrieve_guidelines` and `run_linter` execute and return results to the agent.
4. **Synthesis** — the agent combines guideline matches and linter output into findings, filtering low-confidence or duplicate items.
5. **Structured submission** — the agent finalizes by calling `submit_review`, which enforces the output schema (severity, category, file, line, message, suggested fix, verdict).

## Technology Stack

| Concern | Choice |
|---|---|
| Language | Python 3.11+ |
| LLM | Anthropic Claude (tool use / function calling) |
| API | FastAPI + uvicorn |
| Retrieval | TF-IDF cosine similarity (scikit-learn) over the guideline knowledge base |
| Static analysis | ruff |
| Config | pydantic-settings |
| Testing | pytest |

## Project Structure

```
pr-review-agent/
├── src/
│   ├── agent/       # Agent definition, tool-calling loop, state, run-scoped memory
│   ├── tools/        # diff parsing, guideline retrieval, linting, GitHub fetch
│   ├── models/       # LLM client and embeddings wrappers
│   ├── prompts/      # System and agent prompt templates
│   ├── utils/        # Config, logging, helpers
│   └── api/          # FastAPI routes and request/response schemas
├── tests/            # Unit, tool, and API tests mirroring src/
├── data/
│   ├── knowledge_base/  # Seed guideline documents
│   └── examples.json    # Example diffs for manual evaluation
├── logs/             # Runtime logs (gitignored)
└── main.py           # CLI entrypoint (review / serve)
```

## Installation

```bash
git clone <repo-url>
cd pr-review-agent
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements-dev.txt
cp .env.example .env          # then fill in ANTHROPIC_API_KEY
```

## Configuration

All configuration is via environment variables (see [.env.example](.env.example)):

| Variable | Purpose | Required |
|---|---|---|
| `ANTHROPIC_API_KEY` | Claude API access | Yes |
| `GITHUB_TOKEN` | Higher rate limits / private PRs | No |
| `LOG_LEVEL` | Logging verbosity | No (default `INFO`) |
| `CHROMA_PERSIST_DIR` | Vector store location | No (default `./data/chroma`) |
| `API_HOST` / `API_PORT` | API bind address | No (default `0.0.0.0:8000`) |

## Running Locally

```bash
# CLI
python main.py review --diff path/to.diff
python main.py review --pr-url https://github.com/owner/repo/pull/123

# API server
python main.py serve
```

## Running with Docker

```bash
docker compose up --build
```

## Testing

```bash
pytest
```

## Implementation Progress

- [x] Repository scaffold, configuration, and dependency management
- [x] Logging and error handling foundation
- [x] Core agent and tool-calling loop
- [x] Tools: diff parsing, linting, GitHub fetch
- [x] Knowledge base and retrieval wiring
- [x] End-to-end agent workflow
- [x] REST API and CLI interface
- [ ] Full test suite
- [ ] Finalized documentation

## Future Extensions

- Posting review comments directly back to a GitHub PR
- Multi-language support beyond Python
- Per-author recurring-issue memory across PRs
- Webhook-triggered automatic review on PR open/update
