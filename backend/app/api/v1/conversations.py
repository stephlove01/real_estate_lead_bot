"""Conversation and message endpoints."""

from math import ceil
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import (
    DuplicateExternalMessageError,
    MessageRepository,
)
from app.schemas.conversation import (
    ConversationCreate,
    ConversationPage,
    ConversationRead,
    MessageCreate,
    MessagePage,
    MessageRead,
)
from app.services.conversation_management import (
    ConversationManagementService,
    MessageSenderNotFoundError,
)


router = APIRouter(tags=["conversations"])


def get_conversation_management_service(
    session: Annotated[Session, Depends(get_db)],
) -> ConversationManagementService:
    return ConversationManagementService(
        ConversationRepository(session),
        MessageRepository(session),
    )


@router.post(
    "/conversations",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    payload: ConversationCreate,
    service: Annotated[
        ConversationManagementService,
        Depends(get_conversation_management_service),
    ],
) -> ConversationRead:
    conversation = service.create_conversation(payload)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    return conversation


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationRead,
)
def get_conversation(
    conversation_id: UUID,
    service: Annotated[
        ConversationManagementService,
        Depends(get_conversation_management_service),
    ],
) -> ConversationRead:
    conversation = service.get_conversation(str(conversation_id))
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return conversation


@router.get(
    "/leads/{lead_id}/conversations",
    response_model=ConversationPage,
)
def list_lead_conversations(
    lead_id: UUID,
    service: Annotated[
        ConversationManagementService,
        Depends(get_conversation_management_service),
    ],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> ConversationPage:
    result = service.list_for_lead(
        str(lead_id),
        page=page,
        limit=limit,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    conversations, total = result
    return ConversationPage(
        items=conversations,
        page=page,
        limit=limit,
        total=total,
        total_pages=ceil(total / limit),
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
)
def create_message(
    conversation_id: UUID,
    payload: MessageCreate,
    service: Annotated[
        ConversationManagementService,
        Depends(get_conversation_management_service),
    ],
) -> MessageRead:
    try:
        message = service.create_message(str(conversation_id), payload)
    except DuplicateExternalMessageError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except MessageSenderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return message


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessagePage,
)
def list_messages(
    conversation_id: UUID,
    service: Annotated[
        ConversationManagementService,
        Depends(get_conversation_management_service),
    ],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> MessagePage:
    result = service.list_messages(
        str(conversation_id),
        page=page,
        limit=limit,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    messages, total = result
    return MessagePage(
        items=messages,
        page=page,
        limit=limit,
        total=total,
        total_pages=ceil(total / limit),
    )
