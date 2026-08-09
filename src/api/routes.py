from fastapi import APIRouter, HTTPException

from src.agent.executor import ReviewIncompleteError
from src.agent.workflow import ReviewInputError, run_review
from src.api.schemas import ReviewRequest, ReviewResponse
from src.tools.github_fetch import GitHubFetchError
from src.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/reviews", response_model=ReviewResponse)
def create_review(request: ReviewRequest) -> ReviewResponse:
    try:
        result = run_review(
            diff_text=request.diff_text,
            diff_file_path=request.diff_file_path,
            pr_url=request.pr_url,
        )
    except ReviewInputError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GitHubFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ReviewIncompleteError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except Exception:
        logger.exception("Unexpected failure while generating review")
        raise HTTPException(status_code=500, detail="Internal error while generating the review") from None

    return ReviewResponse.model_validate(result)
