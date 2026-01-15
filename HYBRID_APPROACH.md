# Hybrid LangChain + LiteLLM Architecture

This application uses a hybrid approach combining **LangChain** and **LiteLLM** to get the best of both frameworks.

## Architecture Overview

```
User Request
    ↓
FastAPI Endpoint
    ↓
HistoryCompactionService
    ↓
ChatLiteLLM (LangChain wrapper)
    ↓
LiteLLM (Universal LLM API)
    ↓
LLM Provider (OpenAI, Anthropic, etc.)
```

## Why This Approach?

### LangChain Benefits
1. **Structured Messages**: Type-safe message classes (`HumanMessage`, `AIMessage`, `SystemMessage`)
2. **Composability**: Easy to build chains, add memory, and use agents
3. **Ecosystem**: Access to 1000+ integrations (vector stores, document loaders, tools)
4. **Abstractions**: Clean interface for complex AI workflows
5. **Future-proof**: Easy to add advanced features like RAG, agents, or tools

### LiteLLM Benefits
1. **100+ Providers**: Single API for OpenAI, Anthropic, Azure, Google, Cohere, Hugging Face, Replicate, and more
2. **Automatic Retries**: Built-in retry logic with exponential backoff
3. **Fallbacks**: Automatically try alternative models if primary fails
4. **Cost Tracking**: Track token usage and costs across providers
5. **Rate Limiting**: Built-in rate limit handling
6. **Streaming**: Easy streaming support across all providers

### How They Work Together

```python
from langchain_community.chat_models import ChatLiteLLM
from langchain_core.messages import HumanMessage, SystemMessage

# LangChain interface with LiteLLM backend
llm = ChatLiteLLM(model="gpt-4", temperature=0.7)

# Use LangChain's message types
messages = [
    SystemMessage(content="You are a helpful assistant."),
    HumanMessage(content="Hello!")
]

# LiteLLM handles the API call under the hood
response = await llm.ainvoke(messages)
print(response.content)
```

## Implementation Details

### 1. Compaction Service ([compaction_service.py](backend/compaction_service.py))

```python
class HistoryCompactionService:
    def __init__(self, model: str = None):
        self.model_name = model or settings.default_model
        # Initialize ChatLiteLLM - LangChain wrapper around LiteLLM
        self.llm = ChatLiteLLM(
            model=self.model_name,
            temperature=0.3
        )

    async def compact_history(self, messages, existing_summary):
        # Use LangChain message types
        response = await self.llm.ainvoke([
            SystemMessage(content="You are a helpful assistant..."),
            HumanMessage(content=summary_prompt)
        ])
        return response.content
```

### 2. Main API ([main.py](backend/main.py))

```python
# Create compaction service (which uses ChatLiteLLM)
compaction_service = HistoryCompactionService(model=model)

# Prepare LangChain messages
context_messages = await compaction_service.prepare_context_for_llm(
    conversation, messages, current_artifact
)

# Call LLM through LangChain interface
response = await compaction_service.llm.ainvoke(context_messages)
assistant_content = response.content
```

## Supported Models

Thanks to LiteLLM, you can use any of these providers by just changing the model name:

### OpenAI
```
DEFAULT_MODEL=gpt-4
DEFAULT_MODEL=gpt-4-turbo
DEFAULT_MODEL=gpt-3.5-turbo
```

### Anthropic
```
DEFAULT_MODEL=claude-3-5-sonnet-20241022
DEFAULT_MODEL=claude-3-opus-20240229
```

### Azure OpenAI
```
DEFAULT_MODEL=azure/gpt-4
AZURE_API_KEY=your-key
AZURE_API_BASE=https://your-endpoint.openai.azure.com
```

### Google
```
DEFAULT_MODEL=gemini-pro
GOOGLE_API_KEY=your-key
```

### Cohere
```
DEFAULT_MODEL=command-nightly
COHERE_API_KEY=your-key
```

### And 100+ more providers!

See [LiteLLM's provider documentation](https://docs.litellm.ai/docs/providers) for the complete list.

## Advanced Features (Future)

Because we're using LangChain, we can easily add:

### 1. Conversation Memory
```python
from langchain.memory import ConversationBufferMemory

memory = ConversationBufferMemory(return_messages=True)
```

### 2. RAG (Retrieval Augmented Generation)
```python
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings

vectorstore = Chroma.from_documents(documents, OpenAIEmbeddings())
```

### 3. Tools and Agents
```python
from langchain.agents import initialize_agent, Tool

tools = [
    Tool(name="Calculator", func=calculator, description="..."),
    Tool(name="Search", func=search, description="...")
]
agent = initialize_agent(tools, llm, agent_type="chat-conversational-react-description")
```

### 4. Streaming Responses
```python
async for chunk in llm.astream(messages):
    print(chunk.content, end="", flush=True)
```

### 5. Model Fallbacks (LiteLLM feature)
```python
llm = ChatLiteLLM(
    model="gpt-4",
    fallbacks=["gpt-3.5-turbo", "claude-3-sonnet-20240229"]
)
```

## Installation

To use the hybrid approach, install these dependencies:

```bash
cd backend
pip install -r requirements.txt
```

The key packages are:
- `langchain>=0.1.0` - Core LangChain framework
- `langchain-community>=0.0.20` - Community integrations including ChatLiteLLM
- `litellm>=1.54.0` - Universal LLM API

## Configuration

No special configuration needed! Just set your model in `.env`:

```bash
# Works with any LiteLLM-supported model
DEFAULT_MODEL=gpt-4

# Set appropriate API key(s)
OPENAI_API_KEY=your-key
ANTHROPIC_API_KEY=your-key
# etc.
```

LiteLLM automatically detects the provider from the model name and uses the appropriate API key from environment variables.

## Benefits Summary

| Feature | LangChain Only | LiteLLM Only | Hybrid Approach |
|---------|---------------|--------------|-----------------|
| Message Types | ✅ | ❌ | ✅ |
| 100+ Providers | ❌ | ✅ | ✅ |
| Chains/Agents | ✅ | ❌ | ✅ |
| Auto Retries | ❌ | ✅ | ✅ |
| Cost Tracking | ❌ | ✅ | ✅ |
| RAG Support | ✅ | ❌ | ✅ |
| Fallbacks | Limited | ✅ | ✅ |
| Community Tools | ✅ | ❌ | ✅ |

## Learn More

- [LangChain Documentation](https://python.langchain.com/)
- [LiteLLM Documentation](https://docs.litellm.ai/)
- [ChatLiteLLM Integration](https://python.langchain.com/docs/integrations/chat/litellm)
