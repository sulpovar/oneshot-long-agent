import tiktoken
from typing import List, Dict, Any, Optional, Tuple
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from config import settings
from models import Message, Conversation, Artifact
from datetime import datetime
import re


class HistoryCompactionService:
    """Service for managing conversation history compaction using LangChain."""

    def __init__(self, model: str = None):
        self.model_name = model or settings.default_model
        self.max_tokens = settings.max_history_tokens
        self.keep_recent = settings.keep_recent_messages

        # Initialize LangChain chat model
        self.llm = self._initialize_llm()

    def _initialize_llm(self):
        """Initialize the appropriate LangChain chat model based on model name."""
        # Use LangChain's init_chat_model which auto-detects the provider
        return init_chat_model(
            self.model_name,
            model_provider=self._detect_provider(),
            temperature=0.3
        )

    def _detect_provider(self) -> Optional[str]:
        """Detect the LLM provider from model name."""
        model_lower = self.model_name.lower()
        if "gpt" in model_lower or "openai" in model_lower:
            return "openai"
        elif "claude" in model_lower or "anthropic" in model_lower:
            return "anthropic"
        return None

    def count_tokens(self, text: str) -> int:
        """Count tokens in text using tiktoken."""
        try:
            encoding = tiktoken.encoding_for_model(self.model_name)
        except KeyError:
            # Fallback to cl100k_base for unknown models
            encoding = tiktoken.get_encoding("cl100k_base")

        return len(encoding.encode(text))

    def estimate_messages_tokens(self, messages: List[Message]) -> int:
        """Estimate total tokens for a list of messages."""
        total = 0
        for msg in messages:
            # Count message content
            total += self.count_tokens(msg.content)
            # Add overhead for role and structure (approximate)
            total += 10
        return total

    async def should_compact(self, messages: List[Message]) -> bool:
        """Determine if history should be compacted."""
        if len(messages) <= self.keep_recent:
            return False

        total_tokens = self.estimate_messages_tokens(messages)
        return total_tokens > self.max_tokens

    async def compact_history(
        self,
        messages: List[Message],
        existing_summary: Optional[str] = None
    ) -> Tuple[str, List[Message]]:
        """
        Compact older messages into a summary using LangChain, keeping recent messages intact.

        Returns:
            Tuple of (summary, recent_messages)
        """
        if len(messages) <= self.keep_recent:
            return existing_summary or "", messages

        # Split messages into old (to compact) and recent (to keep)
        messages_to_compact = messages[:-self.keep_recent]
        recent_messages = messages[-self.keep_recent:]

        # Build conversation text from messages to compact
        conversation_text = self._format_messages_for_compaction(messages_to_compact)

        # Create summarization prompt
        summary_prompt = self._build_summarization_prompt(conversation_text, existing_summary)

        # Call LLM to create summary using LangChain
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are a helpful assistant that creates concise summaries of conversations."),
                HumanMessage(content=summary_prompt)
            ])

            summary = response.content.strip()

        except Exception as e:
            print(f"Error during compaction: {e}")
            # Fallback: use simple concatenation
            summary = f"Previous conversation summary:\n{conversation_text[:1000]}..."

        return summary, recent_messages

    def _format_messages_for_compaction(self, messages: List[Message]) -> str:
        """Format messages into a readable text for summarization."""
        formatted = []
        for msg in messages:
            role = msg.role.upper()
            formatted.append(f"{role}: {msg.content}")
        return "\n\n".join(formatted)

    def _build_summarization_prompt(
        self,
        conversation_text: str,
        existing_summary: Optional[str] = None
    ) -> str:
        """Build prompt for summarizing conversation history."""
        if existing_summary:
            return f"""You previously summarized part of this conversation as:

{existing_summary}

Here is the continuation of the conversation that needs to be added to the summary:

{conversation_text}

Please create an updated summary that combines the previous summary with the new conversation turns. Focus on:
- Key topics discussed
- Important decisions or conclusions
- User preferences or requirements mentioned
- Any context needed for future conversation

Keep the summary concise but informative (aim for 200-300 words)."""
        else:
            return f"""Please summarize the following conversation. Focus on:
- Key topics discussed
- Important decisions or conclusions
- User preferences or requirements mentioned
- Any context needed for future conversation

Conversation:
{conversation_text}

Provide a concise but informative summary (aim for 200-300 words)."""

    async def prepare_context_for_llm(
        self,
        conversation: Conversation,
        messages: List[Message],
        current_artifact: Optional[Artifact] = None
    ) -> List[Any]:
        """
        Prepare the full context to send to the LLM using LangChain messages,
        including compacted history, recent messages, and current artifact.
        """
        context_messages = []

        # Add system message
        system_content = "You are a helpful AI assistant."

        # Add compacted history if it exists
        if conversation.compacted_history:
            system_content += f"\n\nContext from earlier in the conversation:\n{conversation.compacted_history}"

        # Add current artifact if it exists
        if current_artifact:
            system_content += f"\n\nCurrent artifact ({current_artifact.artifact_type}):\nTitle: {current_artifact.title}\n\n```{current_artifact.language or ''}\n{current_artifact.content}\n```"

        context_messages.append(SystemMessage(content=system_content))

        # Add recent messages as LangChain message objects
        for msg in messages:
            if msg.role == "user":
                context_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                context_messages.append(AIMessage(content=msg.content))
            elif msg.role == "system":
                context_messages.append(SystemMessage(content=msg.content))

        return context_messages

    def extract_artifact(self, content: str) -> Optional[Dict[str, Any]]:
        """
        Extract artifact from LLM response (code blocks, structured content).
        Returns artifact data or None.
        """
        # Look for code blocks with language specification
        code_block_pattern = r"```(\w+)?\n(.*?)```"
        matches = re.findall(code_block_pattern, content, re.DOTALL)

        if matches:
            # Take the first substantial code block
            for language, code in matches:
                code = code.strip()
                if len(code) > 50:  # Ignore trivial code blocks
                    # Try to extract title from preceding text
                    title = self._extract_artifact_title(content, code)

                    return {
                        "title": title,
                        "content": code,
                        "artifact_type": "code",
                        "language": language or "plaintext"
                    }

        return None

    def _extract_artifact_title(self, full_content: str, artifact_content: str) -> str:
        """Extract a title for the artifact from surrounding context."""
        # Find text before the artifact
        try:
            idx = full_content.index(artifact_content)
            preceding_text = full_content[:idx].strip()

            # Look for common title patterns in the last few lines
            lines = preceding_text.split('\n')
            for line in reversed(lines[-5:]):
                line = line.strip()
                # Look for patterns like "Here's the code:", "File: xyz.py", etc.
                if line and not line.endswith('?'):
                    # Clean up common prefixes
                    for prefix in ["Here's", "Here is", "The", "File:", "```"]:
                        if line.startswith(prefix):
                            line = line[len(prefix):].strip()
                    if line:
                        return line[:100]  # Limit title length

        except ValueError:
            pass

        return "Generated Code"
