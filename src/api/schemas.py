from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ReviewRequest(BaseModel):
    diff_text: str | None = None
    diff_file_path: str | None = None
    pr_url: str | None = None

    @model_validator(mode="after")
    def exactly_one_source(self) -> "ReviewRequest":
        provided = [v for v in (self.diff_text, self.diff_file_path, self.pr_url) if v]
        if len(provided) != 1:
            raise ValueError("Provide exactly one of diff_text, diff_file_path, or pr_url")
        return self


class Finding(BaseModel):
    file: str
    line_start: int
    line_end: int
    severity: Literal["blocker", "warning", "suggestion"]
    category: Literal["correctness", "security", "style", "maintainability"]
    message: str
    suggested_fix: str | None = None


class ReviewResponse(BaseModel):
    verdict: Literal["approve", "request_changes", "comment"]
    summary: str
    findings: list[Finding] = Field(default_factory=list)
