import argparse

import uvicorn

from src.utils.config import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


def serve() -> None:
    settings = get_settings()
    logger.info("Starting API server on %s:%s", settings.api_host, settings.api_port)
    uvicorn.run("src.api.app:app", host=settings.api_host, port=settings.api_port, reload=False)


def main() -> None:
    parser = argparse.ArgumentParser(prog="pr-review-agent", description="PR Review Agent")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("serve", help="Run the API server")

    args = parser.parse_args()

    if args.command == "serve":
        serve()


if __name__ == "__main__":
    main()
