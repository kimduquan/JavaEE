from abc import abstractmethod
import asyncio
import os
from typing import Any, List, Callable
from dataclasses import dataclass
from typing import Optional
from langchain_core.language_models import BaseChatModel
from langchain_litellm.chat_models.litellm import ChatLiteLLM
from langgraph.cache.redis import RedisCache
from langgraph.graph.state import Checkpointer, CompiledStateGraph, dataclass
from langgraph.store.base import BaseStore
from langchain_core.tools import BaseTool
from langchain_core.messages import SystemMessage
from langchain.agents.middleware.types import (
    AgentMiddleware,
    AgentState,
    InputAgentState,
    OutputAgentState
)
from acpremote.server import serve_acp
from langgraph.cache.base import BaseCache

def load_prompt(agent_id: str) -> SystemMessage:
    """Reads a prompt from the file system based on the agent's ID."""
    path = os.path.join("prompts", f"{agent_id}.md")
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return SystemMessage(content=content)
    except FileNotFoundError:
        print(f"Warning: Prompt file not found for {agent_id} at {path}")
        # Fallback to a minimal prompt if file is missing
        return SystemMessage(content=f"You are an AI assistant tasked with the role of {agent_id}.")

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
from deepagents.backends.filesystem import FilesystemBackend
from acp.schema import SessionMode, SessionModeState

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

class EPFAgent:
    def __init__(self, mode: SessionMode, system_prompt: SystemMessage):
        self._mode = mode
        self._system_prompt = system_prompt
        self._middleware = None
        self._tools: List[BaseTool] = []

    def get_model(self, model: str | None) -> BaseChatModel:
        if model is None:
            model = LLM_MODEL
        return ChatLiteLLM(model=model)

    def get_sub_agents(self) -> Optional[List[SubAgent]]:
        # To be overridden by EPFSupavisorAgent
        return None

    def get_checkpointer(self) -> Checkpointer:
        with RedisSaver.from_conn_string(REDIS_URL) as redis_saver:
            redis_saver.setup()
            return redis_saver

    def get_store(self) -> BaseStore:
        with RedisStore.from_conn_string(REDIS_URL) as redis_store:
            redis_store.setup()
            return redis_store

    def get_cache(self) -> BaseCache:
        redis = RedisConnectionFactory.get_redis_connection(REDIS_URL)
        return RedisCache(redis=redis)

    def get_system_prompt(self) -> SystemMessage:
        return self._system_prompt

    def get_tools(self) -> List[BaseTool]:
        return self._tools

    def add_tool(self, tool: BaseTool):
        self._tools.append(tool)

    def get_backend(self, session_context: AgentSessionContext) -> BackendProtocol:
        return FilesystemBackend(root_dir=session_context.cwd, virtual_mode=True)

    def get_memory(self, session_context: AgentSessionContext) -> List[str]:
        return []

    def get_interrupt_on(self) -> InterruptOnConfig:
        return InterruptOnConfig()

    def get_skills(self) -> List[str]:
        return []

    def get_permissions(self) -> List[FilesystemPermission]:
        return []

    def get_middleware(self) -> List[AgentMiddleware[AgentState[Any], None, Any]]:
        return self._middleware

    def get_response_format(self) -> ResponseFormat[EPFAgentResponse]:
        return AutoStrategy(schema=EPFAgentResponse)

    def create_session(self, session_context: AgentSessionContext) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
        model: BaseChatModel = self.get_model(session_context.model)
        tools: list[BaseTool] = self.get_tools()
        system_prompt = self.get_system_prompt(session_context.mode)
        subagents = self.get_sub_agents()
        backend: BackendProtocol = self.get_backend(session_context=session_context)
        skill_sources: list[SkillSource] = []
        memory: list[str] = self.get_memory(session_context=session_context)
        interrupt_on: InterruptOnConfig = self.get_interrupt_on()
        
        middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = [
            FilesystemMiddleware(),
            SubAgentMiddleware(subagents=subagents),
            SummarizationMiddleware(model=model),
            PatchToolCallsMiddleware(),
            SkillsMiddleware(backend=backend, sources=skill_sources),
            # AnthropicPromptCachingMiddleware(),
            MemoryMiddleware(backend=backend, sources=memory),
            HumanInTheLoopMiddleware(interrupt_on=interrupt_on),
            UnsupportedContentMiddleware(),
            ModelRefusalMiddleware()
        ]
        skills: list[str] = self.get_skills()
        permissions: list[FilesystemPermission] = self.get_permissions()
        response_format: ResponseFormat[EPFAgentResponse] = self.get_response_format()
        state_schema = EPFAgentState
        context_schema = EPFAgentContext
        checkpointer = self.get_checkpointer()
        store = self.get_store()
        cache = self.get_cache()
        agent = create_deep_agent(
                model=model,
                tools=tools,
                system_prompt=system_prompt,
                middleware=middleware,
                # subagents=subagents, # Explicitly handle sub-agents through middleware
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

    def get_mode(self) -> SessionMode:
        return self._mode

class EPFSupavisorAgent(EPFAgent):
    def __init__(self, mode: SessionMode, system_prompt: SystemMessage, agents: List[EPFAgent]):
        super().__init__(mode, system_prompt)
        self._agents = agents
        self._sub_agents: List[SubAgent] = []
        for agent in self._agents:
            mode_data = agent.get_mode()
            subagent = SubAgent(
                name=mode_data.name,
                description=mode_data.description,
                tools=agent.get_tools(),
                model=agent.get_model(),
                middleware=agent.get_middleware(),
                interrupt_on=agent.get_interrupt_on(),
                skills=agent.get_skills(),
                permissions=agent.get_permissions(),
                response_format=agent.get_response_format(),
                system_prompt=agent.get_system_prompt().content
            )
            self._sub_agents.append(subagent)

    def get_sub_agents(self) -> List[SubAgent]:
        return self._sub_agents

class PlanAgent(EPFAgent):
    def __init__(self):
        super().__init__(mode=SessionMode(id="plan", name="Plan", description="Plan"), system_prompt=load_prompt("plan"))

class DoAgent(EPFAgent):
    def __init__(self):
        super().__init__(mode=SessionMode(id="do", name="Do", description="Do"), system_prompt=load_prompt("do"))

class CheckAgent(EPFAgent):
    def __init__(self):
        super().__init__(mode=SessionMode(id="check", name="Check", description="Check"), system_prompt=load_prompt("check"))

class ActAgent(EPFAgent):
    def __init__(self):
        super().__init__(mode=SessionMode(id="act", name="Action", description="Action"), system_prompt=load_prompt("act"))

class AutoPilotAgent(EPFSupavisorAgent):
    def __init__(self, plan: PlanAgent, do: DoAgent, check: CheckAgent, act: ActAgent):
        super().__init__(mode=SessionMode(id="auto", name="Autopilot", description="Autopilot"), system_prompt=load_prompt("auto"), agents=[plan, do, check, act])

PLAN_AGENT = PlanAgent()
DO_AGENT = DoAgent()
CHECK_AGENT = CheckAgent()
ACT_AGENT = ActAgent()

AUTO_AGENT = AutoPilotAgent(plan=PLAN_AGENT, do=DO_AGENT, check=CHECK_AGENT, act=ACT_AGENT)

AGENTS: List[EPFAgent] = [
    AUTO_AGENT,
    PLAN_AGENT,
    DO_AGENT,
    CHECK_AGENT,
    ACT_AGENT
]

DEFAULT_AGENT = AUTO_AGENT

AGENT_MODES: list[SessionMode] = []
for agent in AGENTS:
    AGENT_MODES.append(agent.get_mode())

DEFAULT_AGENT_MODE = DEFAULT_AGENT.get_mode()

MODELS: list[BaseChatModel] = [
    ChatLiteLLM(model=LLM_MODEL)
]

def get_agent_models() -> list[dict[str, str]]:
    models: list[dict[str, str]] = []
    for model in MODELS:
        models.append(model.asdict())
    return models

def get_agent_modes() -> SessionModeState:
    return SessionModeState(current_mode_id=DEFAULT_AGENT_MODE.id, available_modes=AGENT_MODES)

def get_agent(session_context: AgentSessionContext) -> EPFAgent:
    for agent in AGENTS:
        if agent.get_mode().id == session_context.mode:
            return agent
    raise ValueError(f"Agent mode {session_context.mode} not found.")

def create_agent_session(session_context: AgentSessionContext) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
    agent = get_agent(session_context=session_context)
    return agent.create_session(session_context=session_context)

async def create_server() -> asyncio.Server:
    models = get_agent_models()
    modes = get_agent_modes()
    acp_agent = AgentServerACP(agent=create_agent_session, modes=modes, models=models, load_sessions=True)
    server = await serve_acp(agent=acp_agent, host=HOST, port=int(PORT))
    return server

async def main() -> None:
    server = await create_server()
    await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())