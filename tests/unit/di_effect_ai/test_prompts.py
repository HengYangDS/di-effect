"""Tests for di_effect_ai.prompts."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_ai.prompts.chat import ChatMessage
from di_effect_ai.prompts.chat import ChatPrompt
from di_effect_ai.prompts.chat import build_prompt
from di_effect_ai.prompts.chat import normalize_messages
from di_effect_ai.prompts.template import PromptTemplate

# ============================================================================
# Tests
# ============================================================================


def test_prompt_template_render() -> None:
    template = PromptTemplate('Hello {name}')
    assert template.render(name='World') == 'Hello World'


def test_chat_message_normalizes() -> None:
    message = ChatMessage(role=' user ', content=' hi ')
    assert message.role == 'user'
    assert message.content == 'hi'


def test_chat_prompt_to_openai_messages() -> None:
    prompt = ChatPrompt((ChatMessage(role='system', content='ready'),))
    assert prompt.to_openai_messages() == [{'role': 'system', 'content': 'ready'}]


def test_normalize_messages_mixed() -> None:
    messages = [
        ChatMessage(role='user', content='hello'),
        {'role': 'system', 'content': 'init'},
    ]
    assert normalize_messages(messages) == [
        {'role': 'user', 'content': 'hello'},
        {'role': 'system', 'content': 'init'},
    ]


def test_normalize_messages_rejects_invalid() -> None:
    with pytest.raises(TypeError):
        normalize_messages([123])


def test_build_prompt_from_dicts() -> None:
    prompt = build_prompt([{'role': ' user ', 'content': ' hi '}])
    assert prompt.to_openai_messages() == [{'role': 'user', 'content': 'hi'}]
