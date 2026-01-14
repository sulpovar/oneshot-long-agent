from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Conversation(Base):
    """Represents a conversation session."""

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    title = Column(String(255), default="New Conversation")

    # Relationships
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    artifacts = relationship("Artifact", back_populates="conversation", cascade="all, delete-orphan")

    # Compacted history (stored as a single summarized message)
    compacted_history = Column(Text, nullable=True)
    compacted_at = Column(DateTime, nullable=True)


class Message(Base):
    """Represents a single message in a conversation."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String(50), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Flag to indicate if this message has been compacted
    is_compacted = Column(Boolean, default=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")


class Artifact(Base):
    """Represents an artifact (code, document, etc.) generated during conversation."""

    __tablename__ = "artifacts"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    artifact_type = Column(String(50), nullable=False)  # 'code', 'markdown', 'json', etc.
    language = Column(String(50), nullable=True)  # Programming language for code artifacts
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Flag to indicate if this is the current/active artifact
    is_current = Column(Boolean, default=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="artifacts")
