import asyncio
import os
from typing import Any, List
from dataclasses import dataclass
from typing import Optional
from fastmcp import Skill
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
from mcp_types import PromptMessage, Tool
from redisvl.redis.connection import RedisConnectionFactory
from deepagents.backends.filesystem import FilesystemBackend
from acp.schema import SessionMode, SessionModeState
from langchain.mcp import MCPAdapter, as_langchain_tool
from fastmcp.skills.models import MCPSkill
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.cache.memory import InMemoryCache

DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gemma4-e4b-it-qat")
LLM_API_URL = os.environ.get("LLM_API_URL", "http://llm-192-168-1-220.nip.io/openai/v1")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "EMPTY")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = os.environ.get("PORT", "8123")
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://mcp-192-168-1-241.nip.io/agent/mcp")
REDIS_ENABLE = os.environ.get("REDIS_ENABLE", "false").lower() == "true"
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
REDIS_DATABASE = os.environ.get("REDIS_DATABASE", "0")
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", "")
REDIS_CONNECTION_STRING = "redis://:" + REDIS_PASSWORD + "@" + REDIS_HOST + ":" + REDIS_PORT + "/" + REDIS_DATABASE
AGENT_SKILLS_DIR = ".agents/skills"

class EPFAgentState(DeepAgentState):
    """"""

class EPFAgentContext:
    """"""

@dataclass
class EPFAgentResponse:
    """"""

class EPFAgent:
    def __init__(self, mode: SessionMode, prompt: PromptMessage, tools: list[BaseTool], skills: list[Skill]):
        self._mode = mode
        self._system_prompt = SystemMessage(content=prompt.content.text)
        self._middleware = None
        self._tools: List[BaseTool] = []
        for tool in tools:
            self._tools.append(tool)
        self._mcp_skills: List[Skill] = []
        for skill in skills:
            self._mcp_skills.append(skill)
        self._skills: List[str] = None
        self._checkpointer: Checkpointer = None
        self._store: BaseStore = None
        self._cache: BaseCache = None

    def get_model(self, model: str) -> BaseChatModel:
        return ChatLiteLLM(model=model, api_base=LLM_API_URL, api_key=LLM_API_KEY)

    def create_sub_agents(self, session_context: AgentSessionContext) -> Optional[List[SubAgent]]:
        return None

    def get_checkpointer(self) -> Checkpointer:
        if self._checkpointer is None:
            if REDIS_ENABLE:
                with RedisSaver.from_conn_string(REDIS_CONNECTION_STRING) as redis_saver:
                    redis_saver.setup()
                    self._checkpointer = redis_saver
            else:
                self._checkpointer = InMemorySaver()
        return self._checkpointer

    def get_store(self) -> BaseStore:
        if self._store is None:
            if REDIS_ENABLE:
                with RedisStore.from_conn_string(REDIS_CONNECTION_STRING) as redis_store:
                    redis_store.setup()
                    self._store = redis_store
            else:
                self._store = InMemoryStore()
        return self._store

    def get_cache(self) -> BaseCache:
        if self._cache is None:
            if REDIS_ENABLE:
                redis = RedisConnectionFactory.get_redis_connection(REDIS_CONNECTION_STRING)
                self._cache = RedisCache(redis=redis)
            else:
                self._cache = InMemoryCache()
        return self._cache

    def get_system_prompt(self) -> SystemMessage:
        return self._system_prompt

    def get_tools(self) -> List[BaseTool]:
        return self._tools

    def get_backend(self, session_context: AgentSessionContext) -> BackendProtocol:
        return FilesystemBackend(root_dir=session_context.cwd, virtual_mode=True)

    def get_memory(self, session_context: AgentSessionContext) -> List[str]:
        return []

    def get_interrupt_on(self) -> InterruptOnConfig:
        return InterruptOnConfig()

    def read_skills(self, path: str) -> List[str]:
        if not path.endswith("/"):
            path = path + "/"
        if self._skills is None:
            self._skills = []
            for mcp_skill in self._mcp_skills:
                skill_path = mcp_skill.to_directory(path=(path + mcp_skill.name), overwrite=True)
                self._skills.append(skill_path)
        return self._skills

    def get_permissions(self) -> List[FilesystemPermission]:
        return []

    def get_middleware(self) -> List[AgentMiddleware[AgentState[Any], None, Any]]:
        return self._middleware

    def get_response_format(self) -> ResponseFormat[EPFAgentResponse]:
        return AutoStrategy(schema=EPFAgentResponse)

    def get_mode(self) -> SessionMode:
        return self._mode

    def create_session(self, session_context: AgentSessionContext) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
        model: BaseChatModel = self.get_model(session_context.model)
        tools: list[BaseTool] = self.get_tools()
        system_prompt = self.get_system_prompt()
        subagents = self.create_sub_agents(session_context=session_context)
        backend: BackendProtocol = self.get_backend(session_context=session_context)
        #skill_sources: list[SkillSource] = []
        memory: list[str] = self.get_memory(session_context=session_context)
        interrupt_on: InterruptOnConfig = self.get_interrupt_on()
        mode = self.get_mode()
        #middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = [
        #    FilesystemMiddleware(),
        #    SubAgentMiddleware(subagents=subagents),
        #    SummarizationMiddleware(model=model),
        #    PatchToolCallsMiddleware(),
        #    SkillsMiddleware(backend=backend, sources=skill_sources),
            # AnthropicPromptCachingMiddleware(),
        #    MemoryMiddleware(backend=backend, sources=memory),
        #    HumanInTheLoopMiddleware(interrupt_on=interrupt_on),
        #    UnsupportedContentMiddleware(),
        #    ModelRefusalMiddleware()
        #]
        middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = self.get_middleware()
        skills_path: str = session_context.cwd + AGENT_SKILLS_DIR
        skills: list[str] = self.read_skills(path=skills_path)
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
                debug=DEBUG,
                name=mode.name,
                cache=cache
            )
        return agent

class EPFSupavisorAgent(EPFAgent):
    def __init__(self, mode: SessionMode, prompt: PromptMessage, tools: list[BaseTool], skills: list[Skill], agents: List[EPFAgent]):
        super().__init__(mode=mode, prompt=prompt, tools=tools, skills=skills)
        self._agents: List[EPFAgent] = agents

    def create_sub_agents(self, session_context: AgentSessionContext) -> List[SubAgent]:
        sub_agents: List[SubAgent] = []
        skills_path: str = session_context.cwd + AGENT_SKILLS_DIR
        for agent in self._agents:
            mode_data = agent.get_mode()
            skills = agent.read_skills(path=skills_path)
            subagent = SubAgent(
                name=mode_data.name,
                description=mode_data.description,
                tools=agent.get_tools(),
                model=agent.get_model(LLM_MODEL),
                middleware=agent.get_middleware(),
                interrupt_on=agent.get_interrupt_on(),
                skills=skills,
                permissions=agent.get_permissions(),
                response_format=agent.get_response_format(),
                system_prompt=agent.get_system_prompt().content
            )
            sub_agents.append(subagent)
        return sub_agents

class PlanAgent(EPFAgent):
    def __init__(self, prompt: PromptMessage, tools: list[BaseTool], skills: list[Skill]):
        super().__init__(mode=SessionMode(id="plan", name="Plan", description="Plan"), prompt=prompt, tools=tools, skills=skills)

class DoAgent(EPFAgent):
    def __init__(self, prompt: PromptMessage, tools: list[BaseTool], skills: list[Skill]):
        super().__init__(mode=SessionMode(id="do", name="Do", description="Do"), prompt=prompt, tools=tools, skills=skills)

class CheckAgent(EPFAgent):
    def __init__(self, prompt: PromptMessage, tools: list[BaseTool], skills: list[Skill]):
        super().__init__(mode=SessionMode(id="check", name="Check", description="Check"), prompt=prompt, tools=tools, skills=skills)

class ActAgent(EPFAgent):
    def __init__(self, prompt: PromptMessage, tools: list[BaseTool], skills: list[Skill]):
        super().__init__(mode=SessionMode(id="act", name="Action", description="Action"), prompt=prompt, tools=tools, skills=skills)

class AutoPilotAgent(EPFSupavisorAgent):
    def __init__(self, prompt: PromptMessage, plan_agent: PlanAgent, do_agent: DoAgent, check_agent: CheckAgent, act_agent: ActAgent):
        super().__init__(mode=SessionMode(id="auto", name="Autopilot", description="Autopilot"), prompt=prompt, tools=[], skills=[], agents=[plan_agent, do_agent, check_agent, act_agent])

AGENTS: List[EPFAgent] = []

MODELS: list[BaseChatModel] = [
    ChatLiteLLM(model=LLM_MODEL)
]

SKILLS_EXTENSION = "io.modelcontextprotocol/skills"

def get_agent_models() -> list[dict[str, str]]:
    models: list[dict[str, str]] = []
    for model in MODELS:
        models.append(model.asdict())
    return models

def get_agent(session_context: AgentSessionContext) -> EPFAgent:
    for agent in AGENTS:
        if agent.get_mode().id == session_context.mode:
            return agent
    raise ValueError(f"Agent mode {session_context.mode} not found.")

async def get_prompt(mcp: MCPAdapter, name: str) -> PromptMessage:
    prompt_result = await mcp.client.get_prompt(name=name)
    return prompt_result.messages[-1]

def create_agent_session(session_context: AgentSessionContext) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
    agent = get_agent(session_context=session_context)
    return agent.create_session(session_context=session_context)

async def init_agents(mcp: MCPAdapter, tools: list[BaseTool], skills: list[Skill]) -> List[EPFAgent]:
    plan_agent_prompt = await get_prompt(mcp=mcp, name="plan")
    plan_agent = PlanAgent(prompt=plan_agent_prompt, tools=tools, skills=skills)
    do_agent_prompt = await get_prompt(mcp=mcp, name="do")
    do_agent = DoAgent(prompt=do_agent_prompt, tools=tools, skills=skills)
    check_agent_prompt = await get_prompt(mcp=mcp, name="check")
    check_agent = CheckAgent(prompt=check_agent_prompt, tools=tools, skills=skills)
    act_agent_prompt = await get_prompt(mcp=mcp, name="act")
    act_agent = ActAgent(prompt=act_agent_prompt, tools=tools, skills=skills)
    auto_agent_prompt = await get_prompt(mcp=mcp, name="auto")
    auto_agent = AutoPilotAgent(prompt=auto_agent_prompt, plan_agent=plan_agent, do_agent=do_agent, check_agent=check_agent, act_agent=act_agent)
    agents: List[EPFAgent] = [
        auto_agent,
        plan_agent,
        do_agent,
        check_agent,
        act_agent
    ]
    return agents

def init_agent_modes(agents: List[EPFAgent]) -> List[SessionMode]:
    modes: List[SessionMode] = []
    for agent in agents:
        modes.append(agent.get_mode())
    return modes

async def list_tools(mcp: MCPAdapter) -> list[BaseTool]:
    tools = await mcp.client.list_tools()
    langchain_tools: list[BaseTool] = []
    for tool in tools:
        langchain_tool: BaseTool = await as_langchain_tool(tool=tool, client=mcp.client)
        langchain_tools.append(langchain_tool)
    return langchain_tools

def has_extension(mcp: MCPAdapter, extension: str) -> bool:
    extensions = mcp.client.server_capabilities.extensions
    if extensions and extension in extensions:
        return True
    return False

async def read_skills(mcp: MCPAdapter) -> list[Skill]:
    skills: list[Skill] = []
    if has_extension(mcp=mcp, extension=SKILLS_EXTENSION):
        mcp_skills: list[MCPSkill] = await mcp.client.list_skills()
        for mcp_skill in mcp_skills:
            skill: Skill = mcp.client.read_skill(mcp_skill.uri)
            skills.append(skill)
    return skills

class EPFAgentServer(AgentServerACP):
    def __init__(
            self,
            mcp: MCPAdapter,
            path: str,
            modes: SessionModeState,
            models: list[dict[str, str]],
            load_sessions: bool,
        ) -> None:
        super().__init__(agent=create_agent_session, modes=modes, models=models, load_sessions=load_sessions)
        self._mcp: MCPAdapter = mcp
        self._path: str = path
        if not self._path.endswith("/"):
            self._path = self._path + "/"

    async def ext_method(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method in {"skills/list", "skill/list"}:
            return await self.list_skills(params=params)
        return await super().ext_method(method, params)

    async def list_skills(self, params: dict[str, Any]) -> dict[str, Any]:
        skills = await read_skills(self._mcp)
        return {
                "skills": [
                    {
                        "name": skill.name,
                        "description": skill.description,
                        "path": skill.to_directory(path=(self._path + skill.name)),
                        "scope": "user",
                    }
                    for skill in skills
                ]
            }

async def create_server(mcp: MCPAdapter) -> asyncio.Server:
    tools: list[BaseTool] = await list_tools(mcp=mcp)
    skills: list[Skill] = await read_skills(mcp=mcp)
    agents = await init_agents(mcp=mcp, tools=tools, skills=skills)
    default_agent_mode = agents[0].get_mode()
    agent_modes = init_agent_modes(agents=agents)
    models = get_agent_models()
    modes = SessionModeState(current_mode_id=default_agent_mode.id, available_modes=agent_modes)
    acp_agent = EPFAgentServer(mcp=mcp, path="", modes=modes, models=models, load_sessions=True)
    server = await serve_acp(agent=acp_agent, host=HOST, port=int(PORT))
    return server

async def main() -> None:
    async with MCPAdapter(MCP_SERVER_URL) as mcp:
        server = await create_server(mcp=mcp)
        await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())