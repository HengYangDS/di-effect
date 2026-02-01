# di-effect-api

API integration helpers for di-effect.

Focus:
- gRPC context extraction
- Request-scope binding helpers
- Optional gRPC channel creation
- Optional MCP client helpers

Public API notes:
- `di_effect_api.grpc.GrpcContext`
- `di_effect_api.grpc.grpc_context_from_call`
- `di_effect_api.grpc.grpc_context_scope`
- `di_effect_api.grpc.create_grpc_channel`
- `di_effect_api.mcp.mcp_client_session`
