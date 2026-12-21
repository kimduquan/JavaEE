import asyncio
import os
from typing import Any, List
from dataclasses import dataclass
from typing import Optional
from deepagents.backends import CompositeBackend, StateBackend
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
from langgraph.checkpoint.redis import AsyncRedisSaver
from langgraph.store.redis import AsyncRedisStore
from mcp_types import GetPromptResult, Prompt
from redisvl.redis.connection import RedisConnectionFactory
from acp.schema import SessionMode, SessionModeState
from langchain.mcp import MCPAdapter, as_langchain_tool
from fastmcp.skills.models import MCPSkill
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.cache.memory import InMemoryCache

DEBUG = os.environ.get("DEBUG", "true").lower() == "true"
LLM_NAME = os.environ.get("LLM_NAME", "gemma4-e4b-it-qat")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "openai")
LLM = LLM_PROVIDER + "/" + LLM_NAME
LLM_API_URL = os.environ.get("LLM_API_URL", "http://llm-192-168-1-220.nip.io/openai/v1")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "EMPTY")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = os.environ.get("PORT", "8123")
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:9197/agent/mcp")
REDIS_ENABLE = os.environ.get("REDIS_ENABLE", "false").lower() == "true"
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
REDIS_DATABASE = os.environ.get("REDIS_DATABASE", "0")
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", "")
REDIS_CONNECTION_STRING = "redis://:" + REDIS_PASSWORD + "@" + REDIS_HOST + ":" + REDIS_PORT + "/" + REDIS_DATABASE
AGENT_SKILLS_DIR = ".agents/skills"

class EPFAgentBackend(StateBackend):

    def __init__(self):
        super().__init__()

class EPFModel:
    def __init__(self, name: str, value: str, model: BaseChatModel, description: str | None = None):
        self.name: str = name
        self.value: str = value
        self.description: str | None = description
        self.model: BaseChatModel = model

    def as_dict(self) -> dict[str, str]:
        data: dict[str, str] = {}
        data["name"] = self.name
        data["value"] = self.value
        data["description"] = self.description
        return data

class EPFAgentState(DeepAgentState):
    """"""

class EPFAgentContext:
    """"""

@dataclass
class EPFAgentResponse:
    """"""

class EPFAgentProvider:

    def __init__(self, checkpointer: Checkpointer, store: BaseStore, cache: BaseCache):
        self._checkpointer: Checkpointer = checkpointer
        self._store: BaseStore = store
        self._cache: BaseCache = cache
        routes: dict[str, BackendProtocol] = {}
        self._backend: BackendProtocol = CompositeBackend(default=EPFAgentBackend(), routes=routes)

    def get_checkpointer(self) -> Checkpointer:
        return self._checkpointer

    def get_store(self) -> BaseStore:
        return self._store

    def get_cache(self) -> BaseCache:
        return self._cache

    def get_backend(self, session_context: AgentSessionContext) -> BackendProtocol:
        return self._backend

class EPFAgent:
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        self._prompt: Prompt = prompt
        self._mode: SessionMode = SessionMode(id=prompt.name, name=prompt.title, description=prompt.description)
        self._system_prompt: SystemMessage = SystemMessage(content=prompt_result.messages[-1].content.text)
        self._middleware: List[AgentMiddleware[AgentState[Any], None, Any]] = None
        self._tools: List[BaseTool] = []
        for tool in tools:
            self._tools.append(tool)
        self._mcp_skills: List[Skill] = []
        for skill in skills:
            self._mcp_skills.append(skill)
        self._skills: List[str] = None
        self._provider: EPFAgentProvider = provider

    def get_model(self, model: str) -> BaseChatModel:
        for agent_model in MODELS:
            if agent_model.value == model:
                return agent_model.model

    def create_sub_agents(self, session_context: AgentSessionContext) -> Optional[List[SubAgent]]:
        return None

    def get_system_prompt(self) -> SystemMessage:
        return self._system_prompt

    def get_tools(self) -> List[BaseTool]:
        return self._tools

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

    def get_prompt(self) -> Prompt:
        return self._prompt

    def get_mode(self) -> SessionMode:
        return self._mode

    def get_provider(self) -> EPFAgentProvider:
        return self._provider

    def create_session(self, session_context: AgentSessionContext) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
        model: BaseChatModel = self.get_model(session_context.model)
        tools: list[BaseTool] = self.get_tools()
        system_prompt = self.get_system_prompt()
        subagents = self.create_sub_agents(session_context=session_context)
        provider: EPFAgentProvider = self.get_provider()
        backend: BackendProtocol = provider.get_backend(session_context=session_context)
        #skill_sources: list[SkillSource] = []
        memory: list[str] = self.get_memory(session_context=session_context)
        interrupt_on: InterruptOnConfig = self.get_interrupt_on()
        prompt = self.get_prompt()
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
        #middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = self.get_middleware()
        skills_path: str = session_context.cwd + AGENT_SKILLS_DIR
        skills: list[str] = self.read_skills(path=skills_path)
        permissions: list[FilesystemPermission] = self.get_permissions()
        response_format: ResponseFormat[EPFAgentResponse] = self.get_response_format()
        agent = create_deep_agent(
                model=model,
                tools=tools,
                system_prompt=system_prompt,
                #middleware=middleware,
                subagents=subagents,
                skills=skills,
                memory=memory,
                permissions=permissions,
                backend=backend,
                interrupt_on=interrupt_on,
                response_format=response_format,
                state_schema=EPFAgentState,
                context_schema=EPFAgentContext,
                checkpointer=provider.get_checkpointer(),
                store=provider.get_store(),
                debug=DEBUG,
                name=prompt.name,
                cache=provider.get_cache()
            )
        return agent

class EPFSupervisorAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, agents: List[EPFAgent], tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__(prompt=prompt, prompt_result=prompt_result, tools=tools, skills=skills, provider=provider)
        self._agents: List[EPFAgent] = agents

    def create_sub_agents(self, session_context: AgentSessionContext) -> List[SubAgent]:
        sub_agents: List[SubAgent] = []
        skills_path: str = session_context.cwd + AGENT_SKILLS_DIR
        for agent in self._agents:
            prompt = agent.get_prompt()
            skills = agent.read_skills(path=skills_path)
            subagent = SubAgent(
                name=prompt.name,
                description=prompt.description,
                tools=agent.get_tools(),
                model=agent.get_model(session_context.model),
                #middleware=agent.get_middleware(),
                interrupt_on=agent.get_interrupt_on(),
                skills=skills,
                permissions=agent.get_permissions(),
                response_format=agent.get_response_format(),
                system_prompt=agent.get_system_prompt().content
            )
            sub_agents.append(subagent)
        return sub_agents

AGENTS: List[EPFAgent] = []

MODELS: list[EPFModel] = [
    EPFModel(name=LLM_NAME, value=LLM, description=LLM_NAME, model=ChatLiteLLM(model=LLM, api_base=LLM_API_URL, api_key=LLM_API_KEY))
]

SKILLS_EXTENSION = "io.modelcontextprotocol/skills"
AGENT_TYPE = "type"
SUPERVISOR_AGENT = "supervisor"
AGENT = "agent"

def get_agent_models() -> list[dict[str, str]]:
    agent_models: list[dict[str, str]] = []
    for model in MODELS:
        agent_models.append(model.as_dict())
    return agent_models

def get_agent(session_context: AgentSessionContext) -> EPFAgent:
    for agent in AGENTS:
        if agent.get_mode().id == session_context.mode:
            return agent
    raise ValueError(f"Agent mode {session_context.mode} not found.")

def create_agent_session(session_context: AgentSessionContext) -> CompiledStateGraph[EPFAgentState, EPFAgentContext, InputAgentState, OutputAgentState[EPFAgentResponse]]:
    agent = get_agent(session_context=session_context)
    return agent.create_session(session_context=session_context)

def get_agent_tools(agent_name: str, tools: list[BaseTool]) -> list[BaseTool]:
    agent_tools: list[BaseTool] = []
    for tool in tools:
        agent = tool.metadata.get(AGENT, "")
        if agent == "" or agent == agent_name:
            agent_tools.append(tool)
    return agent_tools

async def create_agent(mcp: MCPAdapter, prompt: Prompt, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider) -> EPFAgent:
    prompt_result = await mcp.client.get_prompt(name=prompt.name)
    name = prompt.name
    agent_tools = get_agent_tools(agent_name=name, tools=tools)
    agent = EPFAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=skills, provider=provider)
    return agent

async def create_supervisor_agent(mcp: MCPAdapter, supervisor_prompt: Prompt, agents: List[EPFAgent], tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider) -> EPFSupervisorAgent:
    agent_name = supervisor_prompt.name
    supervisor_agent_prompt_result = await mcp.client.get_prompt(name=supervisor_prompt.name)
    agent_tools = get_agent_tools(agent_name=agent_name, tools=tools)
    supervisor_agent = EPFSupervisorAgent(prompt=supervisor_prompt, prompt_result=supervisor_agent_prompt_result, agents=agents, tools=agent_tools, skills=skills, provider=provider)
    return supervisor_agent

async def create_agents(mcp: MCPAdapter, supervisor_prompt: Prompt, agent_prompts: list[Prompt], tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider) -> List[EPFAgent]:
    sub_agents: List[EPFAgent] = []
    for agent_prompt in agent_prompts:
        agent = await create_agent(mcp=mcp, prompt=agent_prompt, tools=tools, skills=skills, provider=provider)
        sub_agents.append(agent)
    supervisor_agent = await create_supervisor_agent(mcp=mcp, supervisor_prompt=supervisor_prompt, agents=sub_agents, tools=tools, skills=skills, provider=provider)
    agents: List[EPFAgent] = [
        supervisor_agent
    ]
    for sub_agent in sub_agents:
        agents.append(sub_agent)
    return agents

async def create_redis_agent_provider(redis_saver: AsyncRedisSaver, redis_store: AsyncRedisStore, connection_string: str) -> EPFAgentProvider:
    await redis_saver.setup()
    await redis_store.setup()
    redis = RedisConnectionFactory.get_async_redis_connection(connection_string)
    redis_cache = RedisCache(redis=redis)
    return EPFAgentProvider(checkpointer=redis_saver, store=redis_store, cache=redis_cache)

def create_memory_agent_provider() -> EPFAgentProvider:
    return EPFAgentProvider(checkpointer=InMemorySaver(), store=InMemoryStore(), cache=InMemoryCache())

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

async def create_agent_server(mcp: MCPAdapter, provider: EPFAgentProvider) -> AgentServerACP:
    tools: list[BaseTool] = await list_tools(mcp=mcp)
    skills: list[Skill] = await read_skills(mcp=mcp)
    prompts: list[Prompt] = await mcp.client.list_prompts()
    supervisor_prompt: Prompt = None
    for prompt in prompts:
        type: str = prompt.meta.get(AGENT_TYPE, "")
        if type == SUPERVISOR_AGENT:
            supervisor_prompt = prompt
    agent_prompts: list[Prompt] = []
    for prompt in prompts:
        supervisor = prompt.meta.get(SUPERVISOR_AGENT, "")
        if(supervisor == supervisor_prompt.name):
            agent_prompts.append(prompt)
    agents = await create_agents(mcp=mcp, supervisor_prompt=supervisor_prompt, agent_prompts=agent_prompts, tools=tools, skills=skills, provider=provider)
    for agent in agents:
        AGENTS.append(agent)
    default_agent_mode = agents[0].get_mode()
    agent_modes = init_agent_modes(agents=agents)
    models = get_agent_models()
    modes = SessionModeState(current_mode_id=default_agent_mode.id, available_modes=agent_modes)
    return EPFAgentServer(mcp=mcp, path="", modes=modes, models=models, load_sessions=True)

async def serve_agent_server(agent_server: AgentServerACP) -> None:
    server = await serve_acp(agent=agent_server, host=HOST, port=int(PORT))
    await server.serve_forever()

async def main() -> None:
    async with MCPAdapter(MCP_SERVER_URL) as mcp:
        if REDIS_ENABLE:
            async with AsyncRedisSaver.from_conn_string(REDIS_CONNECTION_STRING) as redis_saver:
                async with AsyncRedisStore.from_conn_string(REDIS_CONNECTION_STRING) as redis_store:
                    provider = await create_redis_agent_provider(redis_saver=redis_saver, redis_store=redis_store, connection_string=REDIS_CONNECTION_STRING)
                    agent_server = await create_agent_server(mcp=mcp, provider=provider)
                    await serve_agent_server(agent_server=agent_server)
        else:
            provider = create_memory_agent_provider()
            agent_server = await create_agent_server(mcp=mcp, provider=provider)
            await serve_agent_server(agent_server=agent_server)

if __name__ == "__main__":
    asyncio.run(main())