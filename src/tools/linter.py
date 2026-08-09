import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_ruff(file_path: str, content: str) -> list[dict[str, Any]]:
    """Run ruff against file content and return structured issues. Fails safe: returns []."""
    suffix = Path(file_path).suffix or ".py"
    with tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            ["ruff", "check", "--output-format=json", tmp_path],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except FileNotFoundError:
        logger.error("ruff executable not found; is it installed?")
        return []
    except subprocess.TimeoutExpired:
        logger.error("ruff timed out on %s", file_path)
        return []
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    if not result.stdout.strip():
        return []

    try:
        raw_issues = json.loads(result.stdout)
    except json.JSONDecodeError:
        logger.error("Could not parse ruff output for %s", file_path)
        return []

    return [
        {
            "line": issue["location"]["row"],
            "code": issue["code"],
            "message": issue["message"],
        }
        for issue in raw_issues
    ]
