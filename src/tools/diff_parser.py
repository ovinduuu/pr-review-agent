import re
from dataclasses import dataclass, field


@dataclass
class Hunk:
    start_line: int
    line_count: int
    added_lines: list[str] = field(default_factory=list)


@dataclass
class FileDiff:
    path: str
    hunks: list[Hunk] = field(default_factory=list)


_FILE_HEADER = re.compile(r"^\+\+\+ b/(.+)$")
_HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def parse_unified_diff(diff_text: str) -> list[FileDiff]:
    """Parse a unified diff into per-file hunks with their added lines and line numbers."""
    files: list[FileDiff] = []
    current_file: FileDiff | None = None
    current_hunk: Hunk | None = None

    for line in diff_text.splitlines():
        file_match = _FILE_HEADER.match(line)
        if file_match:
            current_file = FileDiff(path=file_match.group(1))
            files.append(current_file)
            current_hunk = None
            continue

        hunk_match = _HUNK_HEADER.match(line)
        if hunk_match and current_file is not None:
            start = int(hunk_match.group(1))
            count = int(hunk_match.group(2)) if hunk_match.group(2) else 1
            current_hunk = Hunk(start_line=start, line_count=count)
            current_file.hunks.append(current_hunk)
            continue

        if current_hunk is not None and line.startswith("+") and not line.startswith("+++"):
            current_hunk.added_lines.append(line[1:])

    return files
