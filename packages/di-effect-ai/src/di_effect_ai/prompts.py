"""Prompt and message primitives.

Responsibility: Define prompt templates and normalize chat message payloads.
Usage: Use when assembling LLM prompts or standardizing chat inputs.
Boundary: Does not invoke models or manage provider clients.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ChatMessage',
    'ChatPrompt',
    'PromptTemplate',
    'build_prompt',
    'normalize_messages',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PromptTemplate:
    """String-based prompt template."""

    template: str

    def render(self, **kwargs: Any) -> str:
        return self.template.format(**kwargs)


@frozen
class ChatMessage:
    """Chat message for LLM interactions."""

    role: str
    content: str

    def __attrs_post_init__(self) -> None:
        role = normalize_non_empty_str(self.role, field='role')
        content = normalize_non_empty_str(self.content, field='content')
        object.__setattr__(self, 'role', role)
        object.__setattr__(self, 'content', content)

    def to_dict(self) -> dict:
        return {'role': self.role, 'content': self.content}


@frozen
class ChatPrompt:
    """Prompt made of chat messages."""

    messages: Tuple[ChatMessage, ...] = field(factory=tuple)

    def to_openai_messages(self) -> List[dict]:
        return [message.to_dict() for message in self.messages]


def normalize_messages(messages: Iterable[Any]) -> List[dict]:
    """Normalize messages into OpenAI-compatible dicts."""
    normalized = []
    for message in messages:
        if isinstance(message, ChatMessage):
            normalized.append(message.to_dict())
        elif isinstance(message, Mapping):
            normalized.append(dict(message))
        else:
            raise TypeError('message must be ChatMessage or mapping')
    return normalized


def build_prompt(messages: Sequence[Mapping[str, str]]) -> ChatPrompt:
    """Build a ChatPrompt from dict messages."""
    items = []
    for item in messages:
        role = item.get('role')
        content = item.get('content')
        items.append(ChatMessage(role=role, content=content))  # type: ignore[arg-type]
    return ChatPrompt(tuple(items))
