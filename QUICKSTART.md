# Quick Start Guide

This guide will help you get the chat application running quickly.

## Prerequisites

- Python 3.8 or higher
- Node.js 16 or higher
- An API key for OpenAI or Anthropic (or any provider supported by LiteLLM)

## Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create environment file:
   ```bash
   cp .env.example .env
   ```

5. Edit `.env` and add your API key(s):
   ```bash
   # For OpenAI
   OPENAI_API_KEY=sk-your-key-here
   DEFAULT_MODEL=gpt-4

   # Or for Anthropic Claude
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   DEFAULT_MODEL=claude-3-5-sonnet-20241022

   # Or both!
   ```

6. Start the backend server:
   ```bash
   uvicorn main:app --reload
   ```

   The backend will be available at http://localhost:8000

## Frontend Setup

1. Open a new terminal and navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Create environment file:
   ```bash
   cp .env.example .env
   ```

4. Start the development server:
   ```bash
   npm start
   ```

   The frontend will open automatically at http://localhost:3000

## Using the Application

1. Click "New Conversation" to start a chat
2. Type your message and press Enter or click Send
3. The AI will respond, and if it generates code or documents, they'll appear in the right panel
4. As you continue chatting, the application will automatically:
   - Compact older messages when history gets too long
   - Show a notice when compaction occurs
   - Keep the most recent messages intact
   - Track the current artifact separately

## How History Compaction Works

The application monitors the total token count of your conversation. When it exceeds the threshold (default: 4000 tokens):

1. The oldest messages are summarized using the LLM
2. The summary is stored and included in future requests as context
3. Recent messages (default: last 5) are kept as-is for continuity
4. You'll see a yellow notification when compaction occurs

This allows for much longer conversations without hitting context limits!

## Model Configuration

You can use any model supported by LiteLLM. Some examples:

### OpenAI Models
- `gpt-4`
- `gpt-4-turbo`
- `gpt-3.5-turbo`

### Anthropic Models
- `claude-3-5-sonnet-20241022`
- `claude-3-opus-20240229`
- `claude-3-sonnet-20240229`

### Other Providers
Thanks to the LiteLLM integration, you can use 100+ LLM providers! Just specify the model name according to [LiteLLM's model naming convention](https://docs.litellm.ai/docs/providers). Examples:

- **Azure OpenAI**: `azure/gpt-4`
- **Google PaLM**: `palm/chat-bison`
- **Cohere**: `command-nightly`
- **Replicate**: `replicate/llama-2-70b-chat`
- **Hugging Face**: `huggingface/bigcode/starcoder`

LiteLLM automatically handles authentication and API differences across providers.

## Troubleshooting

### Backend won't start
- Make sure your virtual environment is activated
- Check that all dependencies are installed: `pip list`
- Verify your `.env` file has valid API keys

### Frontend can't connect to backend
- Ensure the backend is running on port 8000
- Check the `REACT_APP_API_URL` in `frontend/.env`
- Check browser console for CORS errors

### LLM errors
- Verify your API key is correct and has sufficient credits
- Check that the model name is spelled correctly
- Some models may have rate limits or require special access

## Advanced Configuration

Edit `backend/.env` to customize:

- `MAX_HISTORY_TOKENS`: When to trigger compaction (default: 4000)
- `KEEP_RECENT_MESSAGES`: How many recent messages to preserve (default: 5)
- `DEFAULT_MODEL`: Which LLM to use by default

## Next Steps

- Explore the [README.md](README.md) for architecture details
- Check out the code in `backend/compaction_service.py` to understand the compaction algorithm
- Modify the frontend UI in `frontend/src/App.tsx` to customize the interface
