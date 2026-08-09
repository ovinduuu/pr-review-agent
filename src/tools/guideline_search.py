from src.models.embeddings import get_guideline_index


def retrieve_guidelines(file_path: str, snippet: str) -> str:
    matches = get_guideline_index().query(f"{file_path}\n{snippet}")
    if not matches:
        return "No matching guidelines found."
    return "\n\n---\n\n".join(matches)
