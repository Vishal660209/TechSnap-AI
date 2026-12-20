from fastapi import APIRouter, HTTPException, status

from api.schemas import (
    ConversationCreateRequest,
    EscalationRequest,
    ResolveConversationRequest,
    SupportMessageRequest,
)
from support.service import SupportService


router = APIRouter(prefix="/support", tags=["Context-aware Support"])
service = SupportService()


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(request: ConversationCreateRequest):
    return service.create(
        user_id=request.user_id,
        message=request.message,
        tried_steps=request.tried_steps,
    )


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    conversation = service.get(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("/conversations/{conversation_id}/messages")
def add_message(conversation_id: str, request: SupportMessageRequest):
    try:
        response = service.add_message(
            conversation_id,
            request.message,
            request.tried_steps,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if not response:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return response


@router.post("/conversations/{conversation_id}/escalate")
def escalate(conversation_id: str, request: EscalationRequest):
    conversation = service.escalate(conversation_id, request.reason)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("/conversations/{conversation_id}/resolve")
def resolve(conversation_id: str, request: ResolveConversationRequest):
    conversation = service.resolve(conversation_id, request.resolution_note, student_confirmed=True)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.get("/insights")
def get_insights():
    return service.insights()
