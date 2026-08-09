import re
from dataclasses import dataclass

import requests

from src.utils.config import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

_PR_URL_PATTERN = re.compile(r"github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/pull/(?P<number>\d+)")


class GitHubFetchError(Exception):
    pass


@dataclass
class PullRequestDiff:
    diff_text: str
    files: dict[str, str]


def _auth_headers() -> dict[str, str]:
    settings = get_settings()
    headers = {"Accept": "application/vnd.github+json"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    return headers


def fetch_pull_request(pr_url: str) -> PullRequestDiff:
    """Fetch a GitHub PR's diff and the full content of its changed files (read-only)."""
    match = _PR_URL_PATTERN.search(pr_url)
    if not match:
        raise GitHubFetchError(f"Not a recognizable GitHub PR URL: {pr_url}")

    owner, repo, number = match["owner"], match["repo"], match["number"]
    api_base = f"https://api.github.com/repos/{owner}/{repo}/pulls/{number}"

    diff_response = requests.get(
        api_base,
        headers={**_auth_headers(), "Accept": "application/vnd.github.v3.diff"},
        timeout=15,
    )
    if diff_response.status_code != 200:
        raise GitHubFetchError(
            f"Failed to fetch diff ({diff_response.status_code}): {diff_response.text[:200]}"
        )

    files_response = requests.get(f"{api_base}/files", headers=_auth_headers(), timeout=15)
    if files_response.status_code != 200:
        raise GitHubFetchError(
            f"Failed to list PR files ({files_response.status_code}): {files_response.text[:200]}"
        )

    files: dict[str, str] = {}
    for entry in files_response.json():
        if entry.get("status") == "removed":
            continue
        raw_url = entry.get("raw_url")
        path = entry["filename"]
        if not raw_url:
            continue
        content_response = requests.get(raw_url, headers=_auth_headers(), timeout=15)
        if content_response.status_code == 200:
            files[path] = content_response.text
        else:
            logger.warning("Could not fetch content for %s (%s)", path, content_response.status_code)

    return PullRequestDiff(diff_text=diff_response.text, files=files)
