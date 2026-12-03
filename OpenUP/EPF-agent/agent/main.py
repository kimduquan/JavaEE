import asyncio
import os
from langchain_core.language_models import BaseChatModel
from langchain_litellm.chat_models.litellm import ChatLiteLLM
from langgraph.graph.state import CompiledStateGraph, dataclass
from langgraph.store.base import BaseStore
from langchain_core.tools import BaseTool
from langchain_core.messages import SystemMessage
from langchain.agents.middleware.types import (
    AgentMiddleware,
    InputAgentState,
    OutputAgentState
)
from langgraph.types import Checkpointer
from langgraph.cache.base import BaseCache
from langchain.agents.structured_output import AutoStrategy, ResponseFormat
from deepagents.backends.protocol import BackendProtocol
from langchain.agents.middleware import HumanInTheLoopMiddleware, InterruptOnConfig, ModelRefusalMiddleware, SummarizationMiddleware
from deepagents.middleware.patch_tool_calls import PatchToolCallsMiddleware
from deepagents.middleware.filesystem import FilesystemMiddleware, FilesystemPermission
from deepagents.middleware.async_subagents import AsyncSubAgent, AsyncSubAgentMiddleware
from deepagents.middleware.skills import SkillSource, SkillsMiddleware
from deepagents.middleware.unsupported_content import UnsupportedContentMiddleware
from acp import run_agent
from deepagents import DeepAgentState, MemoryMiddleware, SubAgentMiddleware, create_deep_agent
from langgraph.checkpoint.memory import MemorySaver
from deepagents_acp.server import AgentServerACP

LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gemma4-e4b-it-qat")

class EPFAgentState(DeepAgentState):
    """"""

class EPFAgentContext:
    """"""

@dataclass
class EPFAgentResponse:
    """"""

def get_model() -> BaseChatModel :
    return ChatLiteLLM(model=LLM_MODEL)

async def create_sub_agent() -> AsyncSubAgent:
    return None

async def get_checkpointer() -> Checkpointer:
    return MemorySaver()

async def get_store() -> BaseStore:
    return None

async def get_cache() -> BaseCache:
    return None

async def create_agent() -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
    model: BaseChatModel = get_model()
    tools: list[BaseTool] = []
    system_prompt: SystemMessage = None
    subagents: list[AsyncSubAgent] = []
    backend: BackendProtocol = None
    skill_sources: list[SkillSource] = []
    memory: list[str] = []
    interrupt_on: InterruptOnConfig = InterruptOnConfig()
    middleware: list[AgentMiddleware] = [
        FilesystemMiddleware(),
        #SubAgentMiddleware(),
        SummarizationMiddleware(model=model),
        PatchToolCallsMiddleware(),
        AsyncSubAgentMiddleware(async_subagents=subagents),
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
    checkpointer: Checkpointer = await get_checkpointer()
    store: BaseStore = await get_store()
    debug: bool = False
    name: str = ""
    cache: BaseCache = await get_cache()
    agent: CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]] = create_deep_agent(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            middleware=middleware,
            subagents=subagents,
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
            debug=debug,
            name=name,
            cache=cache
        )
    return agent

async def main() -> None:
    agent = await create_agent()
    server = AgentServerACP(agent)
    await run_agent(server)

if __name__ == "__main__":
    asyncio.run(main())