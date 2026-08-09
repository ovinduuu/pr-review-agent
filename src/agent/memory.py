class WorkingMemory:
    """Run-scoped memory: tracks what's already been checked to avoid redundant tool calls."""

    def __init__(self) -> None:
        self._guidelines_checked: set[str] = set()
        self._linted: set[str] = set()

    def mark_guidelines_checked(self, file_path: str) -> None:
        self._guidelines_checked.add(file_path)

    def guidelines_already_checked(self, file_path: str) -> bool:
        return file_path in self._guidelines_checked

    def mark_linted(self, file_path: str) -> None:
        self._linted.add(file_path)

    def already_linted(self, file_path: str) -> bool:
        return file_path in self._linted
