from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import CurrentUser
from app.schemas import FaqAnswer, FaqQuery
from app.services.claude_service import claude_service

router = APIRouter(prefix="/faq", tags=["faq"])


@router.post("/query", response_model=FaqAnswer, summary="FAQ ボットに質問")
def query_faq(payload: FaqQuery, _: CurrentUser) -> FaqAnswer:
    try:
        answer = claude_service.answer_faq(payload.question)
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))
    return FaqAnswer(answer=answer, sources=[])
