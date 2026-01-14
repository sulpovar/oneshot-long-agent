from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class MessageCreate(BaseModel):
    """Schema for creating a new message."""
    content: str = Field(..., min_length=1)


class MessageResponse(BaseModel):
    """Schema for message response."""
    id: int
    role: str
    content: str
    created_at: datetime
    is_compacted: bool = False

    model_config = {"from_attributes": True}


class ArtifactResponse(BaseModel):
    """Schema for artifact response."""
    id: int
    title: str
    content: str
    artifact_type: str
    language: Optional[str] = None
    created_at: datetime
    is_current: bool = False

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    """Schema for creating a new conversation."""
    title: Optional[str] = "New Conversation"


class ConversationResponse(BaseModel):
    """Schema for conversation response."""
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    compacted_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ConversationDetail(ConversationResponse):
    """Schema for detailed conversation with messages and artifacts."""
    messages: List[MessageResponse] = []
    artifacts: List[ArtifactResponse] = []


class ChatRequest(BaseModel):
    """Schema for chat request."""
    message: str = Field(..., min_length=1)
    model: Optional[str] = None


class ChatResponse(BaseModel):
    """Schema for chat response."""
    message: MessageResponse
    artifact: Optional[ArtifactResponse] = None
    compaction_occurred: bool = False
