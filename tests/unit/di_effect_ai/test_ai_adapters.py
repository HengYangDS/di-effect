"""Tests for di_effect_ai provider helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import NoReturn

import pytest

import di_effect_ai.providers.mcp as mcp_provider
import di_effect_ai.providers.openai as openai_provider
from di_effect_ai.providers.langchain import langchain_invoke
from di_effect_ai.providers.llama_index import llama_index_chat
from di_effect_ai.providers.llama_index import llama_index_query
from di_effect_ai.providers.mcp import mcp_register_tools
from di_effect_ai.providers.mcp import mcp_server_from_registry
from di_effect_ai.providers.openai import openai_chat_completion
from di_effect_ai.tooling.registry import ToolRegistry
from di_effect_ai.tooling.registry import ToolSpec
from di_effect_core.exceptions.resolution.optional import DependencyError
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_openai_chat_completion_new_style() -> None:
    calls = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs: object) -> str:
            calls.append(kwargs)
            return 'ok'

    class FakeChat:
        completions = FakeCompletions

    class FakeClient:
        chat = FakeChat()

    class FakeOpenAI:
        def OpenAI(self) -> object:  # noqa: N802
            return FakeClient()

    result = openai_chat_completion(
        [{'role': 'user', 'content': 'hi'}],
        model='gpt',
        openai_module=FakeOpenAI(),
    )
    assert result == 'ok'
    assert calls == [{'model': 'gpt', 'messages': [{'role': 'user', 'content': 'hi'}]}]


def test_openai_chat_completion_deprecated_style_removed() -> None:
    class FakeChatCompletion:
        @staticmethod
        def create(**_kwargs: object) -> str:
            return 'deprecated'

    class FakeOpenAI:
        ChatCompletion = FakeChatCompletion

    with pytest.raises(AttributeError):
        openai_chat_completion(
            [{'role': 'user', 'content': 'hi'}],
            model='gpt',
            openai_module=FakeOpenAI(),
        )


def test_openai_chat_completion_missing_interface() -> None:
    class FakeOpenAI:
        pass

    with pytest.raises(AttributeError):
        openai_chat_completion(
            [{'role': 'user', 'content': 'hi'}], model='gpt', openai_module=FakeOpenAI()
        )


def test_openai_chat_completion_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeOptional:
        def require(self, _feature: object = '') -> NoReturn:
            raise RuntimeError('missing')

    monkeypatch.setattr(openai_provider, '_OPENAI', FakeOptional())
    with pytest.raises(RuntimeError):
        openai_chat_completion([{'role': 'user', 'content': 'hi'}], model='gpt')


def test_langchain_invoke_prefers_invoke() -> None:
    calls = []

    class FakeRunnable:
        def invoke(self, payload: object, **kwargs: object) -> str:
            calls.append((payload, kwargs))
            return 'ok'

    result = langchain_invoke(
        FakeRunnable(),
        {'input': 'hello'},
        config={'trace': True},
        langchain_module=object(),
    )
    assert result == 'ok'
    assert calls == [({'input': 'hello'}, {'config': {'trace': True}})]


def test_langchain_invoke_config_default() -> None:
    calls = []

    class FakeRunnable:
        def invoke(self, payload: object, **kwargs: object) -> str:
            calls.append((payload, kwargs))
            return 'ok'

    result = langchain_invoke(FakeRunnable(), 'hi', langchain_module=object())
    assert result == 'ok'
    assert calls == [('hi', {})]


def test_langchain_invoke_fallbacks() -> None:
    class FakeRun:
        def run(self, payload: object) -> object:
            return payload

    class FakeCallable:
        def __call__(self, payload: object) -> object:
            return payload

    assert langchain_invoke(FakeRun(), 'x', langchain_module=object()) == 'x'
    assert langchain_invoke(FakeCallable(), 'y', langchain_module=object()) == 'y'


def test_langchain_invoke_missing_interface() -> None:
    class FakeRunnable:
        pass

    with pytest.raises(AttributeError):
        langchain_invoke(FakeRunnable(), 'x', langchain_module=object())


def test_llama_index_query_and_chat() -> None:
    class FakeQueryEngine:
        def query(self, prompt: object) -> str:
            return f'query:{prompt}'

    class FakeChatEngine:
        def chat(self, message: object) -> str:
            return f'chat:{message}'

    assert (
        llama_index_query(FakeQueryEngine(), 'hello', llama_index_module=object()) == 'query:hello'
    )
    assert llama_index_chat(FakeChatEngine(), 'world', llama_index_module=object()) == 'chat:world'


def test_llama_index_missing_interface() -> None:
    class FakeEngine:
        pass

    with pytest.raises(AttributeError):
        llama_index_query(FakeEngine(), 'hello', llama_index_module=object())
    with pytest.raises(AttributeError):
        llama_index_chat(FakeEngine(), 'hello', llama_index_module=object())


def test_mcp_server_from_registry_registers_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyFastMCP:
        def __init__(self, name: object, **_kwargs: object) -> None:
            self.name = name
            self.tools = {}

        def tool(self, name: object = None, description: object = None) -> object:
            def decorator(fn: object) -> object:
                self.tools[name or fn.__name__] = {
                    'fn': fn,
                    'description': description or fn.__doc__,
                }
                return fn

            return decorator

    fastmcp_mod = module_double('mcp.server.fastmcp')
    fastmcp_mod.FastMCP = DummyFastMCP
    server_mod = module_double('mcp.server')
    mcp_mod = module_double('mcp')

    monkeypatch.setitem(sys.modules, 'mcp', mcp_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server', server_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server.fastmcp', fastmcp_mod)

    registry = ToolRegistry()
    registry.register(ToolSpec(name='hello', handler=lambda: 'ok', description='hello tool'))

    server = mcp_server_from_registry(registry, name='demo', mcp_module=mcp_mod)
    assert server.name == 'demo'
    assert 'hello' in server.tools
    assert server.tools['hello']['description'] == 'hello tool'


def test_mcp_server_from_registry_missing_fastmcp(monkeypatch: pytest.MonkeyPatch) -> None:
    fastmcp_mod = module_double('mcp.server.fastmcp')
    server_mod = module_double('mcp.server')
    mcp_mod = module_double('mcp')

    monkeypatch.setitem(sys.modules, 'mcp', mcp_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server', server_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server.fastmcp', fastmcp_mod)

    registry = ToolRegistry()
    with pytest.raises(AttributeError):
        mcp_server_from_registry(registry, mcp_module=mcp_mod)


def test_mcp_register_tools_missing_tool_method() -> None:
    class DummyServer:
        pass

    registry = ToolRegistry()
    with pytest.raises(AttributeError):
        mcp_register_tools(DummyServer(), registry, mcp_module=object())


def test_mcp_register_tools_tool_factory_fallback() -> None:
    class DummyServer:
        def __init__(self) -> None:
            self.registered = None

        def tool(self) -> object:
            def decorator(fn: object) -> object:
                self.registered = fn
                return fn

            return decorator

    registry = ToolRegistry()
    registry.register(ToolSpec(name='noop', handler=lambda: None, description='desc'))

    server = DummyServer()
    mcp_register_tools(server, registry, mcp_module=object())
    assert server.registered is not None


def test_mcp_register_tools_without_description() -> None:
    class DummyServer:
        def __init__(self) -> None:
            self.calls = []

        def tool(self, name: object = None, description: object = None) -> object:
            def decorator(fn: object) -> object:
                self.calls.append((name, description, fn))
                return fn

            return decorator

    registry = ToolRegistry()
    registry.register(ToolSpec(name='bare', handler=lambda: None))

    server = DummyServer()
    mcp_register_tools(server, registry, mcp_module=object())
    assert server.calls[0][0] == 'bare'


def test_mcp_wrap_tool_missing_handler() -> None:
    class DummyTool:
        name = 'missing'
        handler = None

    wrapper = mcp_provider._wrap_tool(DummyTool())
    with pytest.raises(AttributeError):
        wrapper()


def test_mcp_wrap_tool_description_and_annotations() -> None:
    def handler(value: int) -> str:
        return str(value)

    tool = ToolSpec(name='annotated', handler=handler, description='doc')
    wrapper = mcp_provider._wrap_tool(tool)
    assert wrapper.__doc__ == 'doc'
    assert wrapper.__annotations__['value'] is int


def test_mcp_wrap_tool_invokes_handler() -> None:
    def handler(value: object) -> object:
        return value + 1

    tool = ToolSpec(name='call', handler=handler)
    wrapper = mcp_provider._wrap_tool(tool)
    assert wrapper(1) == 2


def test_mcp_register_tools_dependency_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeOptional:
        def require(self, _feature: object = '') -> NoReturn:
            raise DependencyError('missing')

    monkeypatch.setattr(mcp_provider, '_MCP', FakeOptional())
    registry = ToolRegistry()
    with pytest.raises(DependencyError):
        mcp_register_tools(object(), registry)


def test_mcp_register_tools_generic_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeOptional:
        def require(self, _feature: object = '') -> NoReturn:
            raise RuntimeError('boom')

    monkeypatch.setattr(mcp_provider, '_MCP', FakeOptional())
    registry = ToolRegistry()
    with pytest.raises(DependencyError):
        mcp_register_tools(object(), registry)


def test_mcp_server_from_registry_import_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_name: object) -> NoReturn:
        raise ImportError('boom')

    monkeypatch.setattr(mcp_provider.importlib, 'import_module', boom)
    registry = ToolRegistry()
    with pytest.raises(DependencyError):
        mcp_server_from_registry(registry, mcp_module=object())
