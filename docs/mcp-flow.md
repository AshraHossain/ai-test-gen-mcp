# MCP Flow

## Goal
Use MCP as the standard boundary between application context and LLM-based test generation.

## Steps
1. An MCP client requests current page context.
2. The server returns structured UI state and action history.
3. A generation tool sends this context to the LLM.
4. The response is converted into ranked test suggestions and starter code.