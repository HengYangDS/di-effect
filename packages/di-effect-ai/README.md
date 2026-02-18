# di-effect-ai

AI adapter helpers for di-effect.

Focus:
- Prompt and chat message helpers
- Tool registry for agent workflows
- Optional OpenAI adapter (client.chat.completions.create only)
- Optional LangChain/LlamaIndex/MCP adapters

Public API notes:
- `di_effect_ai.prompts.template.PromptTemplate`
- `di_effect_ai.prompts.chat.ChatMessage`
- `di_effect_ai.tools.ToolRegistry`
- `di_effect_ai.adapters.openai_chat_completion`
- `di_effect_ai.adapters.langchain_invoke`
- `di_effect_ai.adapters.llama_index_query`
- `di_effect_ai.adapters.llama_index_chat`
- `di_effect_ai.adapters.mcp_server_from_registry`
