"""
Utility for loading and managing prompt templates.
"""
import os
from pathlib import Path
from typing import Dict, Optional


class PromptLoader:
    """Load and manage prompt templates from the prompts directory."""

    def __init__(self, prompts_dir: Optional[str] = None):
        """
        Initialize the prompt loader.

        Args:
            prompts_dir: Path to prompts directory. Defaults to ./prompts
        """
        if prompts_dir is None:
            # Get the directory where this file is located
            current_dir = Path(__file__).parent
            prompts_dir = current_dir / "prompts"

        self.prompts_dir = Path(prompts_dir)
        self._cache: Dict[str, str] = {}

    def load(self, prompt_name: str, use_cache: bool = True, **kwargs) -> str:
        """
        Load a prompt template and optionally substitute variables.

        Args:
            prompt_name: Name of the prompt file (without .txt extension)
            use_cache: Whether to use cached prompt content
            **kwargs: Variables to substitute in the prompt template

        Returns:
            The prompt text with variables substituted

        Raises:
            FileNotFoundError: If the prompt file doesn't exist
        """
        # Load from cache or file
        if use_cache and prompt_name in self._cache:
            prompt_text = self._cache[prompt_name]
        else:
            prompt_path = self.prompts_dir / f"{prompt_name}.txt"

            if not prompt_path.exists():
                raise FileNotFoundError(
                    f"Prompt file not found: {prompt_path}\n"
                    f"Available prompts: {self.list_prompts()}"
                )

            with open(prompt_path, "r", encoding="utf-8") as f:
                prompt_text = f.read()

            # Cache the prompt
            if use_cache:
                self._cache[prompt_name] = prompt_text

        # Substitute variables if provided
        if kwargs:
            prompt_text = prompt_text.format(**kwargs)

        return prompt_text

    def list_prompts(self) -> list[str]:
        """
        List all available prompt templates.

        Returns:
            List of prompt names (without .txt extension)
        """
        if not self.prompts_dir.exists():
            return []

        return [
            f.stem
            for f in self.prompts_dir.glob("*.txt")
            if f.is_file()
        ]

    def reload(self):
        """Clear the cache to force reloading prompts from disk."""
        self._cache.clear()


# Global instance for convenient access
_default_loader = PromptLoader()


def load_prompt(prompt_name: str, **kwargs) -> str:
    """
    Convenience function to load a prompt using the default loader.

    Args:
        prompt_name: Name of the prompt file (without .txt extension)
        **kwargs: Variables to substitute in the prompt template

    Returns:
        The prompt text with variables substituted
    """
    return _default_loader.load(prompt_name, **kwargs)


def list_prompts() -> list[str]:
    """
    Convenience function to list available prompts.

    Returns:
        List of prompt names (without .txt extension)
    """
    return _default_loader.list_prompts()


def reload_prompts():
    """Convenience function to reload all prompts from disk."""
    _default_loader.reload()
