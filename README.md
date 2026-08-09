# PR Review Agent

An autonomous code review agent that analyzes pull request diffs against a team's guideline knowledge base and static analysis output, then produces a structured, prioritized review.

## Problem Statement

Small engineering teams and open-source maintainers rarely have the bandwidth for consistent code review against internal style, security, and maintainability guidelines. Reviews end up inconsistent, guideline knowledge lives in people's heads, and low-signal nitpicks compete with real issues for attention.

This agent reads a diff, decides for itself which files need guideline lookups and which need static analysis, and produces a structured review — file, line, severity, category, rationale, suggested fix — with an overall verdict.

## Features

- Accepts a diff as raw text, a local diff file, or a GitHub PR URL
- Retrieval-grounded guideline checks (not hardcoded rules) via a searchable knowledge base
- Real static analysis (`ruff`) as corroborating evidence
- An actual tool-calling agent loop — the model decides which files need which checks, not a fixed pipeline
- Structured, schema-enforced output (findings + verdict), not free-form text
- REST API and CLI interfaces
- Fails safe: tool failures, malformed input, and exhausted reasoning budgets all produce clear errors rather than fabricated results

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

1. **Normalize input** — resolve a local diff or GitHub PR URL into a unified diff plus the touched files' contents. Deterministic, not agent-driven: there's no judgment involved in fetching a PR's contents.
2. **Reasoning loop** — the agent receives the diff and, per file, decides whether to retrieve relevant guidelines, run the linter, both, or neither (e.g. it skips linting a markdown-only change).
3. **Tool execution** — `retrieve_guidelines` and `run_linter` execute and return results to the agent. Run-scoped memory blocks duplicate calls on a file already checked.
4. **Synthesis** — the agent combines guideline matches and linter output into findings, filtering low-confidence or duplicate items.
5. **Structured submission** — the agent finalizes by calling `submit_review`, which enforces the output schema (severity, category, file, line, message, suggested fix, verdict). Plain-text answers are rejected — a review isn't complete until this tool is called.

## Design Decisions

**A real tool-calling loop, not a fixed pipeline.** The alternative was a deterministic pipeline (parse → retrieve → lint → synthesize) with the LLM invoked only for synthesis. That would be simpler, but which files need linting vs. guideline lookups genuinely varies per PR — letting the model decide is what makes this an agent rather than a templated call. The loop is bounded (8 iterations) and fails with a clear error rather than looping forever.

**TF-IDF retrieval instead of a vector database.** The original plan used Chroma with its default embedding model, but that model is a ~79MB first-run download for what is, at this scale, a handful of short guideline documents. TF-IDF cosine similarity (scikit-learn) needs no download, runs fully offline, and is just as effective at this scale — a vector database would be solving a problem this project doesn't have.

**Input normalization stays outside the agent loop.** Resolving a GitHub PR URL vs. a local diff is a deterministic parsing decision, not a judgment call, so it happens before the agent starts rather than being exposed as a tool the model could call.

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
│   ├── agent/         # Tool schemas, system prompt, executor loop, state, run-scoped memory, workflow wiring
│   ├── tools/          # diff parsing, guideline retrieval, linting, GitHub fetch
│   ├── models/         # LLM client and TF-IDF retrieval index
│   ├── prompts/         # System and agent prompt templates
│   ├── utils/           # Config, logging
│   └── api/             # FastAPI app, routes, request/response schemas
├── tests/              # Unit, tool, workflow, API, and end-to-end integration tests
├── data/
│   ├── knowledge_base/   # Seed guideline documents (style, security, maintainability)
│   └── examples.json     # Manual evaluation scenarios
├── logs/               # Runtime logs (gitignored)
└── main.py             # CLI entrypoint (serve / review)
```

## Installation

```bash
git clone https://github.com/ovinduuu/pr-review-agent.git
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
| `ANTHROPIC_MODEL` | Model to use for review reasoning | No (default `claude-sonnet-5`) |
| `GITHUB_TOKEN` | Higher rate limits / private PRs | No |
| `LOG_LEVEL` | Logging verbosity | No (default `INFO`) |
| `API_HOST` / `API_PORT` | API bind address | No (default `0.0.0.0:8000`) |

## Running Locally

```bash
# Review a local diff
python main.py review --diff path/to.diff

# Review a GitHub PR (read-only: fetches the diff, never posts back)
python main.py review --pr-url https://github.com/owner/repo/pull/123

# API server
python main.py serve
```

### Example CLI output

```
$ python main.py review --diff example.diff
Verdict: request_changes
Summary: One unused import and a bare except clause that swallows errors silently.

[WARNING] app.py:4-4 (style)
  Unused import `os`.
  Suggested fix: Remove the import.

[BLOCKER] worker.py:3-6 (maintainability)
  Bare except clause discards the original error, making failures impossible to debug.
  Suggested fix: Catch the specific exception you expect, or log before re-raising.
```

### Example API usage

```bash
curl -X POST http://localhost:8000/api/reviews \
  -H "Content-Type: application/json" \
  -d '{"pr_url": "https://github.com/owner/repo/pull/123"}'
```

Try the scenarios in [data/examples.json](data/examples.json) against `python main.py review --diff <scenario>` to see how the agent handles known issue types (unused imports, hardcoded secrets, bare excepts, whitespace-only changes).

## Running with Docker

```bash
docker compose up --build
```

## Testing

```bash
pytest          # unit, tool, workflow, API, and integration tests — no real LLM calls
ruff check .     # lint
```

Tests use a scripted fake LLM client rather than calling the real API, so the suite runs fully offline and at no cost. The integration test (`tests/test_integration.py`) exercises real diff parsing, real `ruff` execution, and real guideline retrieval together — only the model call itself is scripted.

## Implementation Progress

- [x] Repository scaffold, configuration, and dependency management
- [x] Logging and error handling foundation
- [x] Core agent and tool-calling loop
- [x] Tools: diff parsing, linting, GitHub fetch
- [x] Knowledge base and retrieval wiring
- [x] End-to-end agent workflow
- [x] REST API and CLI interface
- [x] Full test suite (unit, tool, workflow, API, integration)
- [x] Finalized documentation

## Future Extensions

- Posting review comments directly back to a GitHub PR
- Multi-language support beyond Python
- Per-author recurring-issue memory across PRs
- Webhook-triggered automatic review on PR open/update
