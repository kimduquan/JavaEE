import asyncio
from langchain.mcp.adapter import MCPAdapter
from config import DEBUG, HOST, LLM, MCP_SERVER_URL, PORT, REDIS_CONNECTION_STRING, REDIS_ENABLE, SEARCH_MCP_SERVER_URL
from fastmcp.skills.skill import Skill
from langchain_core.tools.base import BaseTool
from langgraph.checkpoint.redis import AsyncRedisSaver
from langgraph.store.redis import AsyncRedisStore
import litellm
from mcp_types import GetPromptResult, Prompt
from acp.http.asgi import create_asgi_app
import uvicorn
from starlette.requests import Request
from starlette.responses import JSONResponse
from litellm.utils import register_model
from starlette.applications import Starlette
from starlette.routing import Mount

from epf_agent.factory import EPFAgentFactory
from provider import EPFAgentProvider, create_agent_provider, create_local_agent_provider
from util import list_tools, read_skills


SERVERS: list[uvicorn.Server] = []

async def create_agent_factory(mcp: MCPAdapter, provider: EPFAgentProvider) -> EPFAgentFactory:
    tools: list[BaseTool] = await list_tools(mcp=mcp)
    skills: list[Skill] = await read_skills(mcp=mcp)
    prompts: list[Prompt] = await mcp.client.list_prompts()
    prompt_results: dict[str, GetPromptResult] = {}
    for prompt in prompts:
        prompt_result = await mcp.client.get_prompt(name=prompt.name)
        prompt_results[prompt.name] = prompt_result
    return EPFAgentFactory(mcp=mcp, provider=provider, tools=tools, skills=skills, prompts=prompts, prompt_results=prompt_results)

async def health_check(request: Request) -> JSONResponse:
    if len(SERVERS) > 0:
        for server in SERVERS:
            if not server.started:
                return JSONResponse({"status": "down"}, status_code=500)
        return JSONResponse({"status": "up"}, status_code=200)
    return JSONResponse({"status": "down"}, status_code=500)

async def serve_agent_server(agent_factory: EPFAgentFactory):
    agent_app = create_asgi_app(agent_factory=agent_factory.create_agent_connection)
    code_agent_app = create_asgi_app(agent_factory=agent_factory.create_agent_connection)
    app = Starlette(
        debug=DEBUG,
        routes=[
            Mount("/code/", app=code_agent_app, name="epf-code-agent"),
            Mount("/", app=agent_app, name="epf-agent"),
        ]
    )
    app.add_route(path="/healthz", route=health_check, methods=["GET"], name="healthz", include_in_schema=False)
    config = uvicorn.Config(app=app, host=HOST, port=int(PORT))
    config.load_app()
    server = uvicorn.Server(config=config)
    SERVERS.append(server)
    await server.serve()

async def main() -> None:
    if DEBUG:
        litellm.turn_on_debug()
    register_model(model_cost={
        LLM: {
            "max_tokens": 131072,
            "max_input_tokens": 131072,
            "max_output_tokens": 131072,
            "input_cost_per_token": 0.0,
            "output_cost_per_token": 0.0,
            "litellm_provider": "openai",
            "mode": "chat",
            "supports_function_calling": True,
            "supports_tool_choice": True}
            }
        )
    async with MCPAdapter(MCP_SERVER_URL) as mcp:
        if REDIS_ENABLE:
            async with AsyncRedisSaver.from_conn_string(REDIS_CONNECTION_STRING) as redis_saver:
                async with AsyncRedisStore.from_conn_string(REDIS_CONNECTION_STRING) as redis_store:
                    async with MCPAdapter(SEARCH_MCP_SERVER_URL) as search_mcp:
                        provider = await create_agent_provider(redis_saver=redis_saver, redis_store=redis_store, connection_string=REDIS_CONNECTION_STRING, search_mcp=search_mcp)
                        agent_factory = await create_agent_factory(mcp=mcp, provider=provider)
                        await serve_agent_server(agent_factory=agent_factory)
        else:
            provider = create_local_agent_provider()
            agent_factory = await create_agent_factory(mcp=mcp, provider=provider)
            await serve_agent_server(agent_factory=agent_factory)

if __name__ == "__main__":
    asyncio.run(main())