def build_review_request_message(diff_text: str, files: dict[str, str]) -> str:
    file_list = "\n".join(f"- {path}" for path in files) or "(no files detected)"
    return (
        "Review the following pull request diff.\n\n"
        f"Changed files:\n{file_list}\n\n"
        f"Diff:\n```diff\n{diff_text}\n```\n\n"
        "Use the available tools to gather evidence before submitting your review."
    )
