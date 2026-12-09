import asyncio
import os
from typing import Any
from langchain_core.language_models import BaseChatModel
from langchain_litellm.chat_models.litellm import ChatLiteLLM
from langgraph.cache.redis import RedisCache
from langgraph.graph.state import Checkpointer, CompiledStateGraph, dataclass
from langgraph.store.base import BaseStore
from langchain_core.tools import BaseTool
from langchain_core.messages import SystemMessage
from langchain.agents.middleware.types import (
    AgentMiddleware,
    InputAgentState,
    OutputAgentState
)
from acpremote.server import serve_acp
from langgraph.cache.base import BaseCache
from langchain.agents.structured_output import AutoStrategy, ResponseFormat
from deepagents.backends.protocol import BackendProtocol
from langchain.agents.middleware import HumanInTheLoopMiddleware, InterruptOnConfig, ModelRefusalMiddleware, SummarizationMiddleware
from deepagents.middleware.patch_tool_calls import PatchToolCallsMiddleware
from deepagents.middleware.filesystem import FilesystemMiddleware, FilesystemPermission
from deepagents.middleware.skills import SkillSource, SkillsMiddleware
from deepagents.middleware.unsupported_content import UnsupportedContentMiddleware
from deepagents import DeepAgentState, MemoryMiddleware, SubAgent, SubAgentMiddleware, create_deep_agent
from deepagents_acp.server import AgentServerACP, AgentSessionContext
from langgraph.checkpoint.redis import RedisSaver
from langgraph.store.redis import RedisStore
from redisvl.redis.connection import RedisConnectionFactory

DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gemma4-e4b-it-qat")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = os.environ.get("PORT", "8123")
AGENT_NAME = os.environ.get("AGENT_NAME", "EPF-agent")
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
REDIS_DATABASE = os.environ.get("REDIS_DATABASE", "0")
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", "123456")
REDIS_URL = "redis://" + REDIS_PASSWORD + "@" + REDIS_HOST + ":" + REDIS_PORT + "/" + REDIS_DATABASE

class EPFAgentState(DeepAgentState):
    """"""

class EPFAgentContext:
    """"""

@dataclass
class EPFAgentResponse:
    """"""

def get_model() -> BaseChatModel :
    return ChatLiteLLM(model=LLM_MODEL)

def create_sub_agents() -> list[SubAgent]:
    return []

def get_checkpointer() -> Checkpointer:
    with RedisSaver.from_conn_string(REDIS_URL) as redis_saver:
        redis_saver.setup()
        return redis_saver

def get_store() -> BaseStore:
    with RedisStore.from_conn_string(REDIS_URL) as redis_store:
        redis_store.setup()
        return redis_store

def get_cache() -> BaseCache:
    redis = RedisConnectionFactory.get_redis_connection(REDIS_URL)
    return RedisCache(redis=redis)

def create_agent() -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
    model: BaseChatModel = get_model()
    tools: list[BaseTool] = []
    system_prompt: SystemMessage = None
    subagents = create_sub_agents()
    backend: BackendProtocol = None
    skill_sources: list[SkillSource] = []
    memory: list[str] = []
    interrupt_on: InterruptOnConfig = InterruptOnConfig()
    middleware: list[AgentMiddleware] = [
        FilesystemMiddleware(),
        SubAgentMiddleware(subagents=subagents),
        SummarizationMiddleware(model=model),
        PatchToolCallsMiddleware(),
        SkillsMiddleware(backend=backend, sources=skill_sources),
        #AnthropicPromptCachingMiddleware(),
        MemoryMiddleware(backend=backend, sources=memory),
        HumanInTheLoopMiddleware(interrupt_on=interrupt_on),
        UnsupportedContentMiddleware(),
        ModelRefusalMiddleware()
    ]
    skills: list[str] = []
    permissions: list[FilesystemPermission] = []
    response_format: ResponseFormat[EPFAgentResponse] = AutoStrategy(schema=EPFAgentResponse)
    state_schema = EPFAgentState
    context_schema = EPFAgentContext
    checkpointer = get_checkpointer()
    store = get_store()
    cache = get_cache()
    agent: CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]] = create_deep_agent(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            middleware=middleware,
            #subagents=subagents,
            skills=skills,
            memory=memory,
            permissions=permissions,
            backend=backend,
            interrupt_on=interrupt_on,
            response_format=response_format,
            state_schema=state_schema,
            context_schema=context_schema,
            checkpointer=checkpointer,
            store=store,
            debug=DEBUG,
            name=AGENT_NAME,
            cache=cache
        )
    return agent

def create_agent_session(session_context: AgentSessionContext) -> CompiledStateGraph[Any, None, Any, Any]:
    return create_agent()

async def create_server() -> asyncio.Server:
    acp_agent = AgentServerACP(agent=create_agent_session)
    server = await serve_acp(agent=acp_agent, host=HOST, port=int(PORT))
    return server

async def main() -> None:
    server = await create_server()
    await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())