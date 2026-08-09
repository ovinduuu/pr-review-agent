import argparse
import sys

import uvicorn

from src.agent.executor import ReviewIncompleteError
from src.agent.workflow import ReviewInputError, run_review
from src.tools.github_fetch import GitHubFetchError
from src.utils.config import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


def serve() -> None:
    settings = get_settings()
    logger.info("Starting API server on %s:%s", settings.api_host, settings.api_port)
    uvicorn.run("src.api.app:app", host=settings.api_host, port=settings.api_port, reload=False)


def review(args: argparse.Namespace) -> None:
    try:
        result = run_review(diff_file_path=args.diff, pr_url=args.pr_url)
    except (ReviewInputError, GitHubFetchError, ReviewIncompleteError) as exc:
        logger.error("Review failed: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    _print_report(result)


def _print_report(result: dict) -> None:
    print(f"Verdict: {result['verdict']}")
    print(f"Summary: {result['summary']}\n")

    findings = result.get("findings", [])
    if not findings:
        print("No findings.")
        return

    for finding in findings:
        location = f"{finding['file']}:{finding['line_start']}-{finding['line_end']}"
        print(f"[{finding['severity'].upper()}] {location} ({finding['category']})")
        print(f"  {finding['message']}")
        if finding.get("suggested_fix"):
            print(f"  Suggested fix: {finding['suggested_fix']}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(prog="pr-review-agent", description="PR Review Agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("serve", help="Run the API server")

    review_parser = subparsers.add_parser("review", help="Review a diff or GitHub pull request")
    source_group = review_parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--diff", help="Path to a local unified diff file")
    source_group.add_argument("--pr-url", help="URL of a GitHub pull request")

    args = parser.parse_args()

    if args.command == "serve":
        serve()
    elif args.command == "review":
        review(args)


if __name__ == "__main__":
    main()
