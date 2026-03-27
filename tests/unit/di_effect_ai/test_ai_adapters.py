"""Tests for di_effect_ai.adapters."""

# ============================================================================
# Imports
# ============================================================================

import sys
import types

import pytest

import di_effect_ai.adapters as adapters
from di_effect_ai.adapters import langchain_invoke
from di_effect_ai.adapters import llama_index_chat
from di_effect_ai.adapters import llama_index_query
from di_effect_ai.adapters import mcp_register_tools
from di_effect_ai.adapters import mcp_server_from_registry
from di_effect_ai.adapters import openai_chat_completion
from di_effect_ai.tools import ToolRegistry
from di_effect_ai.tools import ToolSpec
from di_effect_core.exceptions.optional import DependencyError

# ============================================================================
# Tests
# ============================================================================


def test_openai_chat_completion_new_style():
    calls = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            calls.append(kwargs)
            return 'ok'

    class FakeChat:
        completions = FakeCompletions

    class FakeClient:
        chat = FakeChat()

    class FakeOpenAI:
        def OpenAI(self):  # noqa: N802
            return FakeClient()

    result = openai_chat_completion(
        [{'role': 'user', 'content': 'hi'}],
        model='gpt',
        openai_module=FakeOpenAI(),
    )
    assert result == 'ok'
    assert calls == [{'model': 'gpt', 'messages': [{'role': 'user', 'content': 'hi'}]}]


def test_openai_chat_completion_deprecated_style_removed():
    class FakeChatCompletion:
        @staticmethod
        def create(**_kwargs):
            return 'deprecated'

    class FakeOpenAI:
        ChatCompletion = FakeChatCompletion

    with pytest.raises(AttributeError):
        openai_chat_completion(
            [{'role': 'user', 'content': 'hi'}],
            model='gpt',
            openai_module=FakeOpenAI(),
        )


def test_openai_chat_completion_missing_interface():
    class FakeOpenAI:
        pass

    with pytest.raises(AttributeError):
        openai_chat_completion(
            [{'role': 'user', 'content': 'hi'}], model='gpt', openai_module=FakeOpenAI()
        )


def test_openai_chat_completion_missing_dependency(monkeypatch):
    class FakeOptional:
        def require(self, _feature=''):
            raise RuntimeError('missing')

    monkeypatch.setattr(adapters, '_OPENAI', FakeOptional())
    with pytest.raises(RuntimeError):
        openai_chat_completion([{'role': 'user', 'content': 'hi'}], model='gpt')


def test_langchain_invoke_prefers_invoke():
    calls = []

    class FakeRunnable:
        def invoke(self, payload, **kwargs):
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


def test_langchain_invoke_config_default():
    calls = []

    class FakeRunnable:
        def invoke(self, payload, **kwargs):
            calls.append((payload, kwargs))
            return 'ok'

    result = langchain_invoke(FakeRunnable(), 'hi', langchain_module=object())
    assert result == 'ok'
    assert calls == [('hi', {})]


def test_langchain_invoke_fallbacks():
    class FakeRun:
        def run(self, payload):
            return payload

    class FakeCallable:
        def __call__(self, payload):
            return payload

    assert langchain_invoke(FakeRun(), 'x', langchain_module=object()) == 'x'
    assert langchain_invoke(FakeCallable(), 'y', langchain_module=object()) == 'y'


def test_langchain_invoke_missing_interface():
    class FakeRunnable:
        pass

    with pytest.raises(AttributeError):
        langchain_invoke(FakeRunnable(), 'x', langchain_module=object())


def test_llama_index_query_and_chat():
    class FakeQueryEngine:
        def query(self, prompt):
            return f'query:{prompt}'

    class FakeChatEngine:
        def chat(self, message):
            return f'chat:{message}'

    assert (
        llama_index_query(FakeQueryEngine(), 'hello', llama_index_module=object()) == 'query:hello'
    )
    assert llama_index_chat(FakeChatEngine(), 'world', llama_index_module=object()) == 'chat:world'


def test_llama_index_missing_interface():
    class FakeEngine:
        pass

    with pytest.raises(AttributeError):
        llama_index_query(FakeEngine(), 'hello', llama_index_module=object())
    with pytest.raises(AttributeError):
        llama_index_chat(FakeEngine(), 'hello', llama_index_module=object())


def test_mcp_server_from_registry_registers_tools(monkeypatch):
    class DummyFastMCP:
        def __init__(self, name, **_kwargs):
            self.name = name
            self.tools = {}

        def tool(self, name=None, description=None):
            def decorator(fn):
                self.tools[name or fn.__name__] = {
                    'fn': fn,
                    'description': description or fn.__doc__,
                }
                return fn

            return decorator

    fastmcp_mod = types.ModuleType('mcp.server.fastmcp')
    fastmcp_mod.FastMCP = DummyFastMCP
    server_mod = types.ModuleType('mcp.server')
    mcp_mod = types.ModuleType('mcp')

    monkeypatch.setitem(sys.modules, 'mcp', mcp_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server', server_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server.fastmcp', fastmcp_mod)

    registry = ToolRegistry()
    registry.register(ToolSpec(name='hello', handler=lambda: 'ok', description='hello tool'))

    server = mcp_server_from_registry(registry, name='demo', mcp_module=mcp_mod)
    assert server.name == 'demo'
    assert 'hello' in server.tools
    assert server.tools['hello']['description'] == 'hello tool'


def test_mcp_server_from_registry_missing_fastmcp(monkeypatch):
    fastmcp_mod = types.ModuleType('mcp.server.fastmcp')
    server_mod = types.ModuleType('mcp.server')
    mcp_mod = types.ModuleType('mcp')

    monkeypatch.setitem(sys.modules, 'mcp', mcp_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server', server_mod)
    monkeypatch.setitem(sys.modules, 'mcp.server.fastmcp', fastmcp_mod)

    registry = ToolRegistry()
    with pytest.raises(AttributeError):
        mcp_server_from_registry(registry, mcp_module=mcp_mod)


def test_mcp_register_tools_missing_tool_method():
    class DummyServer:
        pass

    registry = ToolRegistry()
    with pytest.raises(AttributeError):
        mcp_register_tools(DummyServer(), registry, mcp_module=object())


def test_mcp_register_tools_tool_factory_fallback():
    class DummyServer:
        def __init__(self):
            self.registered = None

        def tool(self):
            def decorator(fn):
                self.registered = fn
                return fn

            return decorator

    registry = ToolRegistry()
    registry.register(ToolSpec(name='noop', handler=lambda: None, description='desc'))

    server = DummyServer()
    mcp_register_tools(server, registry, mcp_module=object())
    assert server.registered is not None


def test_mcp_register_tools_without_description():
    class DummyServer:
        def __init__(self):
            self.calls = []

        def tool(self, name=None, description=None):
            def decorator(fn):
                self.calls.append((name, description, fn))
                return fn

            return decorator

    registry = ToolRegistry()
    registry.register(ToolSpec(name='bare', handler=lambda: None))

    server = DummyServer()
    mcp_register_tools(server, registry, mcp_module=object())
    assert server.calls[0][0] == 'bare'


def test_mcp_wrap_tool_missing_handler():
    class DummyTool:
        name = 'missing'
        handler = None

    wrapper = adapters._wrap_tool(DummyTool())
    with pytest.raises(AttributeError):
        wrapper()


def test_mcp_wrap_tool_description_and_annotations():
    def handler(value: int) -> str:
        return str(value)

    tool = ToolSpec(name='annotated', handler=handler, description='doc')
    wrapper = adapters._wrap_tool(tool)
    assert wrapper.__doc__ == 'doc'
    assert wrapper.__annotations__['value'] is int


def test_mcp_wrap_tool_invokes_handler():
    def handler(value):
        return value + 1

    tool = ToolSpec(name='call', handler=handler)
    wrapper = adapters._wrap_tool(tool)
    assert wrapper(1) == 2


def test_mcp_register_tools_dependency_error(monkeypatch):
    class FakeOptional:
        def require(self, _feature=''):
            raise DependencyError('missing')

    monkeypatch.setattr(adapters, '_MCP', FakeOptional())
    registry = ToolRegistry()
    with pytest.raises(DependencyError):
        mcp_register_tools(object(), registry)


def test_mcp_register_tools_generic_error(monkeypatch):
    class FakeOptional:
        def require(self, _feature=''):
            raise RuntimeError('boom')

    monkeypatch.setattr(adapters, '_MCP', FakeOptional())
    registry = ToolRegistry()
    with pytest.raises(DependencyError):
        mcp_register_tools(object(), registry)


def test_mcp_server_from_registry_import_error(monkeypatch):
    def boom(_name):
        raise ImportError('boom')

    monkeypatch.setattr(adapters.importlib, 'import_module', boom)
    registry = ToolRegistry()
    with pytest.raises(DependencyError):
        mcp_server_from_registry(registry, mcp_module=object())
