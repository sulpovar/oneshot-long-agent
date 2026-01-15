# Prompts Directory

This directory contains all prompt templates used by the application. Externalizing prompts makes them easier to:
- Edit and fine-tune without touching code
- Version control and track changes
- A/B test different variations
- Collaborate with non-technical team members

## Prompt Files

### System Prompts
- **assistant_system.txt** - Base system prompt for the AI assistant
- **summarization_system.txt** - System prompt for conversation summarization

### Summarization Prompts
- **summarization_initial.txt** - First-time conversation summarization
- **summarization_update.txt** - Update existing summary with new conversation

### Context Prompts
- **context_history.txt** - Template for including compacted history
- **context_artifact.txt** - Template for including current artifact

## Template Variables

Prompts can include template variables in `{variable_name}` format:

- `{conversation_text}` - The conversation to summarize
- `{existing_summary}` - Previously created summary
- `{compacted_history}` - Compacted conversation history
- `{artifact_type}` - Type of artifact (e.g., "code", "markdown")
- `{title}` - Artifact title
- `{language}` - Programming language for code artifacts
- `{content}` - Artifact content

## Usage

Prompts are loaded automatically by the `PromptLoader` utility in `prompt_loader.py`.

Example:
```python
from prompt_loader import load_prompt

# Load a prompt
prompt = load_prompt("summarization_initial", conversation_text="Hello world")
```

## Best Practices

1. **Keep prompts focused** - Each file should have a single, clear purpose
2. **Use clear variable names** - Make it obvious what values will be substituted
3. **Document changes** - Use git commits to track prompt iterations
4. **Test variations** - Try different phrasings to optimize results
5. **Include examples** - When helpful, include few-shot examples in prompts
