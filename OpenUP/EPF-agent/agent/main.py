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
    __session_id: str
    def __init__(self, authorization: HTTPAuthorizationCredentials, claims: Any, organization: str, session_id: str):
        self.__authorization = authorization
        self.__claims = claims
        self.__organization = organization
        self.__session_id = session_id

    def get_session_id(self) -> str:
        return self.__session_id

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

async def create_agent(
        session_id: str,
        model: BaseChatModel,
        tools: list[BaseTool],
        system_prompt: SystemMessage,
        subagents: list[AsyncSubAgent],
        middleware: list[AgentMiddleware],
        skill_sources: list[SkillSource],
        memory: list[str],
        interrupt_on: InterruptOnConfig = InterruptOnConfig(),
        permissions: list[FilesystemPermission] = [],
        response_format: ResponseFormat[EPFAgentResponse] = AutoStrategy(schema=EPFAgentResponse),
        state_schema=EPFAgentState,
        context_schema=EPFAgentContext,
        
        checkpointer: Checkpointer = None,
        store: BaseStore = None,
        cache: BaseCache = None,
        debug: bool = False,
        name: str = "",
    ) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
        # Default checkpointer, store, and cache for non-remote use cases (if needed)
        checkpointer = checkpointer if checkpointer else await get_checkpointer(session_id)
        store = store if store else await get_store(session_id)
        cache = cache if cache else await get_cache(session_id)

        agent: CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]] = create_deep_agent(
                model=model,
                tools=tools,
                system_prompt=system_prompt,
                middleware=middleware,
                subagents=subagents,
                skills=skill_sources,
                memory=memory,
                permissions=permissions,
                backend=BackendProtocol(), # Initialize backend explicitly
                interrupt_on=interrupt_on,
                response_format=response_format,
                state_schema=state_schema,
                context_schema=context_schema,
                checkpointer=checkpointer,
                store=store,
                cache=cache,
                debug=debug,
                name=name,
        )
        return agent

async def main() -> None:
    agent = await create_agent()
    server = AgentServerACP(agent)
    await run_agent(server)

if __name__ == "__main__":
    asyncio.run(main())