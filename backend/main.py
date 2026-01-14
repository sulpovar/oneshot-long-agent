from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List
import os

from database import get_db, init_db
from models import Conversation, Message, Artifact
from schemas import (
    ConversationCreate,
    ConversationResponse,
    ConversationDetail,
    ChatRequest,
    ChatResponse,
    MessageResponse,
    ArtifactResponse,
)
from compaction_service import HistoryCompactionService
from config import settings
from litellm import acompletion
from datetime import datetime

# Set API keys from settings
if settings.openai_api_key:
    os.environ["OPENAI_API_KEY"] = settings.openai_api_key
if settings.anthropic_api_key:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key

app = FastAPI(title="Chat with History Compaction", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    await init_db()


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Chat API with History Compaction"}


@app.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    conversation_data: ConversationCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new conversation."""
    conversation = Conversation(title=conversation_data.title)
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return conversation


@app.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(db: AsyncSession = Depends(get_db)):
    """List all conversations."""
    result = await db.execute(select(Conversation).order_by(Conversation.updated_at.desc()))
    conversations = result.scalars().all()
    return conversations


@app.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific conversation with all messages and artifacts."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Load messages
    messages_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .where(Message.is_compacted == False)
        .order_by(Message.created_at)
    )
    messages = messages_result.scalars().all()

    # Load artifacts
    artifacts_result = await db.execute(
        select(Artifact)
        .where(Artifact.conversation_id == conversation_id)
        .order_by(Artifact.created_at.desc())
    )
    artifacts = artifacts_result.scalars().all()

    return ConversationDetail(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        compacted_at=conversation.compacted_at,
        messages=messages,
        artifacts=artifacts,
    )


@app.post("/conversations/{conversation_id}/chat", response_model=ChatResponse)
async def chat(
    conversation_id: int,
    chat_request: ChatRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Send a message in a conversation and get a response.
    Handles history compaction and artifact extraction automatically.
    """
    # Get conversation
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Store user message
    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=chat_request.message
    )
    db.add(user_message)
    await db.commit()
    await db.refresh(user_message)

    # Get all non-compacted messages
    messages_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .where(Message.is_compacted == False)
        .order_by(Message.created_at)
    )
    messages = list(messages_result.scalars().all())

    # Initialize compaction service
    model = chat_request.model or settings.default_model
    compaction_service = HistoryCompactionService(model=model)

    # Check if compaction is needed
    compaction_occurred = False
    if await compaction_service.should_compact(messages):
        # Perform compaction
        new_summary, recent_messages = await compaction_service.compact_history(
            messages,
            conversation.compacted_history
        )

        # Update conversation with new summary
        conversation.compacted_history = new_summary
        conversation.compacted_at = datetime.utcnow()

        # Mark compacted messages
        messages_to_mark = messages[:-settings.keep_recent_messages]
        for msg in messages_to_mark:
            await db.execute(
                update(Message)
                .where(Message.id == msg.id)
                .values(is_compacted=True)
            )

        messages = recent_messages
        compaction_occurred = True
        await db.commit()

    # Get current artifact
    current_artifact_result = await db.execute(
        select(Artifact)
        .where(Artifact.conversation_id == conversation_id)
        .where(Artifact.is_current == True)
        .order_by(Artifact.updated_at.desc())
    )
    current_artifact = current_artifact_result.scalar_one_or_none()

    # Prepare context for LLM
    context_messages = await compaction_service.prepare_context_for_llm(
        conversation,
        messages,
        current_artifact
    )

    # Call LLM
    try:
        response = await acompletion(
            model=model,
            messages=context_messages,
            temperature=0.7,
        )

        assistant_content = response.choices[0].message.content

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calling LLM: {str(e)}")

    # Store assistant message
    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=assistant_content
    )
    db.add(assistant_message)

    # Extract artifact if present
    artifact_data = compaction_service.extract_artifact(assistant_content)
    new_artifact = None

    if artifact_data:
        # Mark all previous artifacts as not current
        await db.execute(
            update(Artifact)
            .where(Artifact.conversation_id == conversation_id)
            .values(is_current=False)
        )

        # Create new artifact
        new_artifact = Artifact(
            conversation_id=conversation_id,
            title=artifact_data["title"],
            content=artifact_data["content"],
            artifact_type=artifact_data["artifact_type"],
            language=artifact_data.get("language"),
            is_current=True
        )
        db.add(new_artifact)

    # Update conversation timestamp
    conversation.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(assistant_message)

    if new_artifact:
        await db.refresh(new_artifact)

    return ChatResponse(
        message=MessageResponse.model_validate(assistant_message),
        artifact=ArtifactResponse.model_validate(new_artifact) if new_artifact else None,
        compaction_occurred=compaction_occurred
    )


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a conversation and all its messages and artifacts."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    await db.delete(conversation)
    await db.commit()

    return {"message": "Conversation deleted successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
