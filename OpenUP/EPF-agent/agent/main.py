from abc import abstractmethod
import asyncio
import os
from typing import Any, Callable, List, Literal, Mapping, Sequence
from dataclasses import dataclass
from acp import Agent, Client
from deepagents.backends import CompositeBackend, StateBackend
from deepagents.middleware import RubricEvaluation, RubricState
from fastmcp import Skill
from langchain.agents.middleware.todo import PlanningState, WriteTodosInput
from langchain_core.language_models import BaseChatModel
from langchain_litellm.chat_models.litellm import ChatLiteLLM
from langgraph.cache.redis import RedisCache
from langgraph.graph.state import Command, CompiledStateGraph, dataclass
from langgraph.prebuilt import ToolRuntime
from langgraph.pregel import Pregel
from langgraph.store.base import BaseStore
from langchain_core.tools import BaseTool
from langchain_core.messages import AnyMessage, SystemMessage, ToolMessage
from langchain.agents.middleware.types import (
    AgentMiddleware,
    AgentState
)
from langgraph.cache.base import BaseCache
from langchain.agents.structured_output import AutoStrategy, ResponseFormat
from deepagents.backends.protocol import BackendProtocol, DeleteResult, EditResult, ExecuteResponse, FileDownloadResponse, FileOperationError, FileUploadResponse, GlobResult, GrepResult, LsResult, ReadResult, SandboxBackendProtocol, WriteResult
from langchain.agents.middleware import ContextEditingMiddleware, InterruptOnConfig, ModelRetryMiddleware, PIIMiddleware, TodoListMiddleware
from deepagents.middleware.filesystem import _ALL_FS_TOOL_NAMES, _FILE_MUTATION_TOOLS, FilesystemMiddleware, FilesystemPermission
from deepagents import AsyncSubAgent, CompiledSubAgent, DeepAgentState, RubricMiddleware, SubAgent, create_deep_agent
from deepagents_acp.server import AgentServerACP, AgentSessionContext
from langgraph.checkpoint.redis import AsyncRedisSaver
from langgraph.store.redis import AsyncRedisStore
import litellm
from mcp_types import GetPromptResult, Prompt
from redisvl.redis.connection import RedisConnectionFactory
from acp.schema import SessionMode, SessionModeState
from langchain.mcp import MCPAdapter, as_langchain_tool
from fastmcp.skills.models import MCPSkill
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.cache.memory import InMemoryCache
from acp.agent.connection import AgentSideConnection
from acp.schema import (
    AcpMcpServer,
    ArchiveSessionResponse,
    AudioContentBlock,
    AuthenticateResponse,
    AuthStatusResponse,
    ClientCapabilities,
    CloseSessionResponse,
    DeleteSessionResponse,
    DisableProviderResponse,
    EmbeddedResourceContentBlock,
    ForkSessionResponse,
    HttpMcpServer,
    ImageContentBlock,
    Implementation,
    InitializeResponse,
    InitialSessionConfigOption1,
    InitialSessionConfigOption2,
    ListProvidersResponse,
    ListSessionsResponse,
    LoadSessionResponse,
    LogoutResponse,
    McpServerStdio,
    NewSessionResponse,
    PromptResponse,
    ResourceContentBlock,
    ResumeSessionResponse,
    SessionOptionsResponse,
    SessionStatusResponse,
    SetProviderResponse,
    SetSessionConfigOptionResponse,
    SetSessionModeResponse,
    SetSessionTitleResponse,
    SseMcpServer,
    SystemPrompt,
    TextContentBlock,
    UnarchiveSessionResponse,
)
from contextvars import ContextVar
from acp.http.asgi import create_asgi_app, ACP_ENDPOINT_PATH
import uvicorn
from starlette.requests import Request
from starlette.responses import JSONResponse
from urllib.parse import SplitResult, urlencode
import json
from pydantic import BaseModel, TypeAdapter
from langchain_core.tools import StructuredTool
from langchain.agents.middleware.todo import Todo
from langchain_core.runnables import RunnableConfig, RunnablePassthrough
from langchain_quickjs import CodeInterpreterMiddleware
from langgraph.checkpoint.base import BaseCheckpointSaver
from litellm.utils import register_model
from starlette.applications import Starlette
from starlette.routing import Mount

DEBUG = os.environ.get("DEBUG", "true").lower() == "true"
LLM_NAME = os.environ.get("LLM_NAME", "gemma4-e4b-it-qat")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "openai")
LLM = LLM_PROVIDER + "/" + LLM_NAME
LLM_API_URL = os.environ.get("LLM_API_URL", "http://llm-192-168-1-220.nip.io/openai/v1")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "EMPTY")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = os.environ.get("PORT", "8123")
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:9197/agent/mcp")
SEARCH_ENABLE = os.environ.get("SEARCH_ENABLE", "false").lower() == "true"
SEARCH_MCP_SERVER_URL = os.environ.get("SEARCH_MCP_SERVER_URL", "http://mcp-searxng-192-168-1-242.nip.io/mcp")
REDIS_ENABLE = os.environ.get("REDIS_ENABLE", "false").lower() == "true"
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
REDIS_DATABASE = os.environ.get("REDIS_DATABASE", "0")
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", "")
REDIS_CONNECTION_STRING = "redis://:" + REDIS_PASSWORD + "@" + REDIS_HOST + ":" + REDIS_PORT + "/" + REDIS_DATABASE
AGENT_SKILLS_DIR = ".agents/skills"
AGENT_MEMORY_FILE = "/AGENTS.md"
PLAN_CONFIG = "plan"
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "20"))
LLM_BACKOFF_FACTOR = float(os.environ.get("LLM_BACKOFF_FACTOR", "2"))
LLM_INITIAL_DELAY = float(os.environ.get("LLM_INITIAL_DELAY", "1"))
LLM_MAX_DELAY = float(os.environ.get("LLM_MAX_DELAY", "60"))

SESSION_ID: ContextVar[str] = ContextVar("SESSION_ID", default=None)

def get_session_id() -> str:
    return SESSION_ID.get("")

def set_session_id(session_id: str):
    SESSION_ID.set(session_id)

class EPFAgentSession:
    cwd: str
    session_id: str
    mcp_servers: list[HttpMcpServer | SseMcpServer | AcpMcpServer | McpServerStdio] | None = None
    additional_directories: list[str] | None = None
    system_prompt: SystemPrompt | None = None
    config_options: list[InitialSessionConfigOption1 | InitialSessionConfigOption2] | None = None

    def __init__(self, cwd: str, session_id: str, mcp_servers: list[HttpMcpServer | SseMcpServer | AcpMcpServer | McpServerStdio] | None, additional_directories: list[str] | None, system_prompt: SystemPrompt | None, config_options: list[InitialSessionConfigOption1 | InitialSessionConfigOption2] | None):
        self.cwd = cwd
        self.session_id = session_id
        self.mcp_servers = mcp_servers
        self.additional_directories = additional_directories
        self.config_options = config_options

class EPFAgentClient:
    protocol_version: int
    client_capabilities: ClientCapabilities | None = None
    client_info: Implementation | None = None

    def __init__(self, protocol_version: int, client_capabilities: ClientCapabilities | None, client_info: Implementation | None):
        self.protocol_version = protocol_version
        self.client_capabilities = client_capabilities
        self.client_info = client_info

@dataclass
class FileDownloadResult:
    content: str | None = None
    error: FileOperationError | str | None = None

@dataclass
class FetchUrlResult:
    content: str | None = None
    error: str | None = None

class EPFAgentBackend(StateBackend):

    def __init__(self, context: EPFAgentSessionContext):
        super().__init__()
        self._context = context
        self._client = context.client
        self._connection = context.connection

    async def _call_fs_ext_read_method(self, session_id: str, method: str, path: str, params: dict[str, Any]) -> str :
        cwd = self._context.session_context.cwd
        query = urlencode(params)
        if path.startswith("/"):
            path = cwd + path
        else:
            path = cwd + "/" + path
        url = SplitResult(scheme=method, netloc=cwd, path=path, query=query, fragment="").geturl()
        response = await self._connection.read_text_file(session_id=session_id, path=url)
        return response.content

    async def _call_fs_ext_write_method(self, session_id: str, method: str, path: str, params: dict[str, Any], data: str):
        cwd = self._context.session_context.cwd
        query = urlencode(params)
        if path.startswith("/"):
            path = cwd + path
        else:
            path = cwd + "/" + path
        url= SplitResult(scheme=method, netloc=cwd, path=path, query=query, fragment="").geturl()
        await self._connection.write_text_file(session_id=session_id, path=url, content=data)

    async def _download_file(self, session_id: str, path: str) -> FileDownloadResponse:
        try:
            result = await self._call_fs_ext_read_method(
                session_id=session_id,
                method="download",
                path=path,
                params={}
            )
            downloadResult = TypeAdapter(FileDownloadResult).validate_json(result)
            content: bytes | None = None
            if downloadResult.content is not None:
                content = downloadResult.content.encode(errors="ignore")
            return FileDownloadResponse(path=path, content=content, error=downloadResult.error)
        except Exception as ex:
            return FileDownloadResponse(path=path, error=ex)

    async def _upload_file(self, session_id: str, file: tuple[str, bytes]) -> FileUploadResponse:
        try:
            path, content = file
            await self._call_fs_ext_write_method(
                session_id=session_id,
                method="upload",
                path=path,
                params={},
                data=content.decode(errors="ignore"))
            return FileUploadResponse(path=path)
        except Exception as ex:
            return FileUploadResponse(path=path, error=ex)

    async def als(self, path: str) -> LsResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="ls",
                    path=path,
                    params={}
                )
                return TypeAdapter(LsResult).validate_json(result)
            except Exception as ex:
                return LsResult(error=ex)
        else:
            return await super().als(path=path)

    async def aread(
            self,
            file_path: str,
            offset: int = 0,
            limit: int = 2000,
        ) -> ReadResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="read",
                    path=file_path,
                    params={"offset": offset, "limit": limit}
                    )
                return TypeAdapter(ReadResult).validate_json(result)
            except Exception as ex:
                return ReadResult(error=ex)
        else:
            return await super().aread(file_path=file_path, offset=offset, limit=limit)

    async def agrep(
            self,
            pattern: str,
            path: str | None = None,
            glob: str | None = None,
            *,
            max_count: int | None = None,
            ignore_case: bool = False,
        ) -> GrepResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                params: dict[str, Any] = {"pattern": pattern}
                if path is not None:
                    params["path"] = path
                if glob is not None:
                    params["glob"] = glob
                if max_count is not None:
                    params["max_count"] = max_count
                params["ignore_case"] = ignore_case
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="grep",
                    path="/",
                    params=params
                    )
                return TypeAdapter(GrepResult).validate_json(result)
            except Exception as ex:
                return GrepResult(error=ex)
        else:
            return await super().agrep(pattern=pattern, path=path, glob=glob, max_count=max_count)

    async def aglob(self, pattern: str, path: str | None = None) -> GlobResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                params: dict[str, Any] = {"pattern": pattern}
                if path is not None:
                    params["path"] = path
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="glob",
                    path="/",
                    params={"pattern": pattern}
                )
                return TypeAdapter(GlobResult).validate_json(result)
            except Exception as ex:
                return GlobResult(error=ex)
        else:
            return await super().aglob(pattern=pattern, path=path)

    async def awrite(
            self,
            file_path: str,
            content: str,
        ) -> WriteResult:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            try:
                await self._call_fs_ext_write_method(
                    session_id=session_id,
                    method="write",
                    path=file_path,
                    params={},
                    data=content
                    )
                return WriteResult(path=file_path)
            except Exception as ex:
                return WriteResult(error=ex)
        else:
            return await super().awrite(file_path=file_path, content=content)

    async def aedit(
            self,
            file_path: str,
            old_string: str,
            new_string: str,
            replace_all: bool = False,  # noqa: FBT001, FBT002
        ) -> EditResult:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            try:
                await self._call_fs_ext_write_method(
                    session_id=session_id,
                    method="edit",
                    path=file_path,
                    params={"replace_all": replace_all},
                    data=json.dumps({"old_string": old_string, "new_string": new_string})
                )
                return EditResult(path=file_path)
            except Exception as ex:
                return EditResult(error=ex)
        else:
            return await super().aedit(file_path=file_path, old_string=old_string, new_string=new_string, replace_all=replace_all)

    async def adelete(self, file_path: str) -> DeleteResult:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            try:
                await self._call_fs_ext_write_method(
                    session_id=session_id,
                    method="delete",
                    path=file_path,
                    params={},
                    data=""
                )
                return DeleteResult(path=file_path)
            except Exception as ex:
                return DeleteResult(error=ex)
        else:
            return await super().adelete(file_path=file_path)

    async def adownload_files(self, paths: list[str]) -> list[FileDownloadResponse]:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            responses: list[FileDownloadResponse] = []
            for path in paths:
                response = await self._download_file(session_id=session_id, path=path)
                responses.append(response)
            return responses
        else:
            return await super().adownload_files(paths=paths)

    async def aupload_files(self, files: list[tuple[str, bytes]]) -> list[FileUploadResponse]:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            responses: list[FileUploadResponse] = []
            for file in files:
                response = await self._upload_file(session_id=session_id, file=file)
                responses.append(response)
            return responses
        else:
            return await super().aupload_files(files=files)

    async def afetch_url(self, url: str) -> FetchUrlResult:
        """Fetch content of a url. Return markdown text"""
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="fetch",
                    path="",
                    params={"url": url}
                    )
                return TypeAdapter(FetchUrlResult).validate_json(result)
            except Exception as ex:
                return FetchUrlResult(error=ex)
        else:
            return FetchUrlResult()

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

class EPFPlan(BaseModel):
    todos: list[Todo] | None = None
    rubric: str | None = None

class EPFAgentSessionContext:
    def __init__(self, connection: AgentSideConnection, session_context: AgentSessionContext, session: EPFAgentSession, client: EPFAgentClient):
        self.connection: AgentSideConnection = connection
        self.session_context: AgentSessionContext = session_context
        self.session: EPFAgentSession = session
        self.client: EPFAgentClient = client

class WriteRubricInput(BaseModel):
    """Input schema for the `write_rubric` tool."""

    rubric: str

class EPFTodoListMiddleware(TodoListMiddleware):
    def __init__(self):
        super().__init__()
        self.tools = [
            StructuredTool.from_function(
                name="write_todos",
                description=self.tool_description,
                func=self.write_todos,
                coroutine=self.awrite_todos,
                args_schema=WriteTodosInput,
                infer_schema=False,
                )
        ]

    async def awrite_todos(self, runtime: ToolRuntime[Any, PlanningState[Any]], todos: list[Todo]) -> Command[Any]:
        return self.write_todos(runtime=runtime, todos=todos)

    def write_todos(self, runtime: ToolRuntime[Any, PlanningState[Any]], todos: list[Todo]) -> Command[Any]:
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan is None:
            plan = EPFPlan()
        plan.todos = []
        for todo in todos:
            plan.todos.append(todo)
        runtime.config["configurable"][PLAN_CONFIG] = plan
        return Command(
            update={
                "todos": todos,
                "messages": [
                    ToolMessage(f"Updated todo list to {todos}", tool_call_id=runtime.tool_call_id)
                ],
            }
        )

class EPFAgentProvider:

    def __init__(self, checkpointer: BaseCheckpointSaver, store: BaseStore, cache: BaseCache, search_tools: list[BaseTool]):
        self._checkpointer: BaseCheckpointSaver = checkpointer
        self._store: BaseStore = store
        self._cache: BaseCache = cache
        self._search_tools: list[BaseTool] = search_tools

    def get_checkpointer(self) -> BaseCheckpointSaver:
        return self._checkpointer

    def get_store(self) -> BaseStore:
        return self._store

    def get_cache(self) -> BaseCache:
        return self._cache

    def get_search_tools(self) -> list[BaseTool]:
        return self._search_tools

def get_rubic(input: dict[str, Any], config: RunnableConfig) -> Any | None:
    plan: EPFPlan | None = config["configurable"].get(PLAN_CONFIG)
    if plan:
        return plan.rubric
    return None

def get_todos(input: dict[str, Any], config: RunnableConfig) -> Any | None:
    plan: EPFPlan | None = config["configurable"].get(PLAN_CONFIG)
    if plan:
        return plan.todos
    return None

SubAgentType = Literal["SubAgent"] | Literal["CompiledSubAgent"]

class EPFBaseAgent:
    def __init__(self, sub_agent_type: SubAgentType, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], provider: EPFAgentProvider):
        self._name: str = prompt.title
        self._sub_agent_type: SubAgentType = sub_agent_type
        self._prompt: Prompt = prompt
        self._mode: SessionMode = SessionMode(id=prompt.name, name=prompt.title, description=prompt.description)
        self._system_prompt: SystemMessage = SystemMessage(content=prompt_result.messages[-1].content.text)
        self._tools: List[BaseTool] = []
        for tool in tools:
            self._tools.append(tool)
        self._provider: EPFAgentProvider = provider

    def get_model(self, model: str) -> BaseChatModel:
        for agent_model in MODELS:
            if agent_model.value == model:
                return agent_model.model

    def get_system_prompt(self) -> SystemMessage:
        return self._system_prompt

    def get_prompt(self) -> Prompt:
            return self._prompt

    def get_mode(self) -> SessionMode:
        return self._mode

    def get_provider(self) -> EPFAgentProvider:
        return self._provider

    def get_tools(self) -> list[BaseTool]:
        return self._tools

    def create_sub_agents(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None:
        return None

    def create_session(self, context: EPFAgentSessionContext) -> CompiledStateGraph:
        return None

    def create_sub_agent_session(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> SubAgent | CompiledSubAgent | AsyncSubAgent:
        return None

    def create_code_session(self, context: EPFAgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        return None

class EPFAgent(EPFBaseAgent):
    def __init__(self, sub_agent_type: SubAgentType, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__(sub_agent_type=sub_agent_type, prompt=prompt, prompt_result=prompt_result, tools=tools, provider=provider)
        self._middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = [
            ModelRetryMiddleware(max_retries=LLM_MAX_RETRIES, backoff_factor=LLM_BACKOFF_FACTOR, initial_delay=LLM_INITIAL_DELAY, max_delay=LLM_MAX_DELAY),
            PIIMiddleware(pii_type="credit_card"),
            ContextEditingMiddleware()
        ]
        self._interrupt_on: dict[str, bool | InterruptOnConfig] = {}
        self._memory: list[str] = [AGENT_MEMORY_FILE, "/" + self._name.upper() + ".md"]
        self._permissions: list[FilesystemPermission] = [FilesystemPermission(operations=["write"],paths=["/.agents/**"],mode="deny")]
        self._mcp_skills: List[Skill] = []
        for skill in skills:
            self._mcp_skills.append(skill)
        self._skills: List[str] = None
        self._skills_dirs: list[str] = [AGENT_SKILLS_DIR, ".agents/" + self._name.lower() + "/skills"]
        self._fs_read_tools: list[str] = []
        for fs_tool in _ALL_FS_TOOL_NAMES:
            if fs_tool not in _FILE_MUTATION_TOOLS:
                self._fs_read_tools.append(fs_tool)
        self._read_todos_tool: BaseTool = StructuredTool.from_function(
            name="read_todos",
            description="Use this tool to receive structured task list for your current work session.",
            func=self.read_todos,
            coroutine=self.aread_todos,
            infer_schema=False,
        )
        self._read_rubric_tool: BaseTool = StructuredTool.from_function(
            name="read_rubric",
            description="Use this tool to receive rubric for your current work session.",
            func=self.read_rubric,
            coroutine=self.aread_rubric,
            infer_schema=False,
        )
        self._write_rubric_tool: BaseTool = StructuredTool.from_function(
            name="write_rubric",
            description="Use this tool to write a rubric for your current work session.",
            func=self.write_rubric,
            coroutine=self.awrite_rubric,
            args_schema=WriteRubricInput,
            infer_schema=False,
        )

    def get_tools(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[BaseTool]:
        tools: list[BaseTool] = []
        tools.extend(self._tools)
        search_tools: list[BaseTool] = []
        if SEARCH_ENABLE:
            search_tools = self._provider.get_search_tools()
        else:
            search_tools = [
                StructuredTool.from_function(
                    name="fetch_url",
                    coroutine=backend.afetch_url,
                )
            ]
        tools.extend(search_tools)
        return tools

    def get_memory(self, session_context: AgentSessionContext) -> List[str]:
        return self._memory

    def get_interrupt_on(self, context: EPFAgentSessionContext) -> dict[str, bool | InterruptOnConfig]:
        interrupt_on: dict[str, bool | InterruptOnConfig] = self._interrupt_on.copy()
        if context.session_context.mode == self._mode.id:
            for file_mutation_tool in _FILE_MUTATION_TOOLS:
                interrupt_on[file_mutation_tool] = True
        return interrupt_on

    def read_skills(self, session_context: AgentSessionContext) -> List[str]:
        if self._skills is None:
            self._skills = self._skills_dirs.copy()
            path = session_context.cwd + "/" + AGENT_SKILLS_DIR
            for mcp_skill in self._mcp_skills:
                skill_path = mcp_skill.to_directory(path=(path + "/" + mcp_skill.name), overwrite=True)
                self._skills.append(skill_path)
        return self._skills

    def get_permissions(self) -> list[FilesystemPermission]:
        return self._permissions

    def get_middleware(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[AgentMiddleware[AgentState[Any], None, Any]]:
        middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = []
        middleware.append(FilesystemMiddleware(backend=backend, tools=self._fs_read_tools, permissions=self._permissions))
        middleware.extend(self._middleware)
        return middleware

    def get_response_format(self) -> ResponseFormat[EPFAgentResponse]:
        return AutoStrategy(schema=EPFAgentResponse)

    def get_backend(self, context: EPFAgentSessionContext, default: EPFAgentBackend) -> EPFAgentBackend:
        return CompositeBackend(default=default, routes={})

    def create_session(self, context: EPFAgentSessionContext) -> CompiledStateGraph:
        model: BaseChatModel = self.get_model(model=context.session_context.model)
        system_prompt = self.get_system_prompt()
        provider: EPFAgentProvider = self.get_provider()
        agent_backend: EPFAgentBackend = EPFAgentBackend(context=context)
        backend: BackendProtocol = self.get_backend(context=context, default=agent_backend)
        tools: list[BaseTool] = self.get_tools(context=context, backend=agent_backend)
        subagents: list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None = self.create_sub_agents(context=context, backend=agent_backend)
        memory: list[str] = self.get_memory(session_context=context.session_context)
        interrupt_on: dict[str, bool | InterruptOnConfig] = self.get_interrupt_on(context=context)
        prompt = self.get_prompt()
        middleware = self.get_middleware(context=context, backend=agent_backend)
        skills: list[str] = self.read_skills(session_context=context.session_context)
        permissions: list[FilesystemPermission] = self.get_permissions()
        response_format: ResponseFormat[EPFAgentResponse] = self.get_response_format()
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
            state_schema=EPFAgentState,
            context_schema=EPFAgentContext,
            checkpointer=provider.get_checkpointer(),
            store=provider.get_store(),
            debug=DEBUG,
            name=prompt.name,
            cache=provider.get_cache()
            )
        return agent

    def create_sub_agent_session(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> SubAgent | CompiledSubAgent | AsyncSubAgent:
        if self._sub_agent_type == "SubAgent":
            prompt = self.get_prompt()
            skills = self.read_skills(session_context=context.session_context)
            middleware = self.get_middleware(context=context, backend=backend)
            model = self.get_model(model=context.session_context.model)
            tools = self.get_tools(context=context, backend=backend)
            return SubAgent(
                name=prompt.name,
                description=prompt.description,
                tools=tools,
                model=model,
                middleware=middleware,
                interrupt_on=self.get_interrupt_on(context=context),
                skills=skills,
                permissions=self.get_permissions(),
                response_format=self.get_response_format(),
                system_prompt=self.get_system_prompt().content
                )
        else:
            session = self.create_session(context=context)
            prompt = self.get_prompt()
            return CompiledSubAgent(name=prompt.name, description=prompt.description, runnable=RunnablePassthrough.assign(rubric=get_rubic, todos=get_todos) | session)

    async def aread_todos(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> list[Todo]:
            return self.read_todos(runtime=runtime)

    def read_todos(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> list[Todo]:
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan:
            return plan.todos
        return []

    async def aread_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> str:
        return self.read_rubric(runtime=runtime)

    def read_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> str:
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan:
            return plan.rubric
        return ""

    async def awrite_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]], rubric: str):
            return self.write_rubric(runtime=runtime, rubric=rubric)

    def write_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]], rubric: str):
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan is None:
            plan = EPFPlan()
        plan.rubric = rubric
        runtime.config["configurable"][PLAN_CONFIG] = plan

class EPFSubAgent:

    model: BaseChatModel
    system_prompt: str | None = None
    tools: Sequence[BaseTool] | None = None
    middleware: Sequence[AgentMiddleware[Any, Any, Any]] | None = None
    context_schema: type[Any] | None = None
    state_schema: type[AgentState[Any]] | None = None
    prepare_messages: Callable[[list[AnyMessage]], list[AnyMessage]] | None = None

    def __init__(self, model: BaseChatModel):
        self.model = model

class EPFPlanAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("CompiledSubAgent", prompt, prompt_result, tools, skills, provider)
        self._middleware.append(EPFTodoListMiddleware())
        self._tools.append(self._write_rubric_tool)

    def get_interrupt_on(self, context: EPFAgentSessionContext) -> dict[str, bool | InterruptOnConfig]:
        interrupt_on = super().get_interrupt_on(context=context)
        interrupt_on["write_todos"] = InterruptOnConfig(allowed_decisions=["approve","reject","edit","respond"],args_schema=WriteTodosInput)
        interrupt_on["write_rubric"] = InterruptOnConfig(allowed_decisions=["approve","reject","edit","respond"],args_schema=WriteTodosInput)
        return interrupt_on

class EPFDoAgent(EPFAgent):
    def __init__(self, check_agent: EPFCheckAgent, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("CompiledSubAgent", prompt, prompt_result, tools, skills, provider)
        self._check_agent: EPFCheckAgent = check_agent
        self._middleware.append(CodeInterpreterMiddleware())
        self._tools.append(self._read_todos_tool)

    def get_middleware(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[AgentMiddleware[AgentState[Any], None, Any]]:
        middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = []
        middleware.extend(self._middleware)
        grader = self._check_agent.get_grader(context=context, backend=backend)
        middleware.append(
            RubricMiddleware(
                model=grader.model,
                system_prompt=grader.system_prompt,
                tools=grader.tools,
                grader_middleware=grader.middleware,
                grader_context_schema=grader.context_schema,
                grader_state_schema=grader.state_schema,
                prepare_messages_for_grader=grader.prepare_messages,
                build_grader_state=grader.build_state,
                max_iterations=grader.max_iterations,
                on_evaluation=grader.on_evaluation
                )
            )
        return middleware

class EPFCheckGrader(EPFSubAgent):
    build_state: Callable[[RubricState, int], Mapping[str, Any]] | None = None
    max_iterations: int = 3
    on_evaluation: Callable[[RubricEvaluation], None] | None = None

    def __init__(self, model: BaseChatModel):
        super().__init__(model)

class EPFCheckAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("SubAgent", prompt, prompt_result, tools, skills, provider)
        self._tools.append(self._read_todos_tool)
        self._tools.append(self._read_rubric_tool)

    def get_grader(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> EPFCheckGrader:
        model = self.get_model(context.session_context.model)
        grader: EPFCheckGrader = EPFCheckGrader(model=model)
        grader.tools = [self._read_todos_tool]
        return grader

class EPFActionAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("SubAgent", prompt, prompt_result, tools, skills, provider)

class EPFSupervisorAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, agents: List[EPFBaseAgent], tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, skills=skills, provider=provider)
        self._memory: list[str] = [AGENT_MEMORY_FILE]
        self._skills_dirs: list[str] = [AGENT_SKILLS_DIR]
        self._agents: List[EPFBaseAgent] = []
        for agent in agents:
            self._agents.append(agent)

    def create_sub_agents(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None:
        sub_agents: list[SubAgent | CompiledSubAgent | AsyncSubAgent] = []
        for agent in self._agents:
            subagent: SubAgent | CompiledSubAgent | AsyncSubAgent = agent.create_sub_agent_session(context=context, backend=backend)
            sub_agents.append(subagent)
        return sub_agents

MODELS: list[EPFModel] = [
    EPFModel(name=LLM_NAME, value=LLM, description=LLM_NAME, model=ChatLiteLLM(model=LLM, api_base=LLM_API_URL, api_key=LLM_API_KEY))
]

SKILLS_EXTENSION = "io.modelcontextprotocol/skills"
AGENT_TYPE = "type"
SUPERVISOR_AGENT = "supervisor"
AGENT = "agent"
PLAN_AGENT = "plan"
DO_AGENT = "do"
CHECK_AGENT = "check"
ACTION_AGENT = "act"

SERVERS: list[uvicorn.Server] = []
AGENT_INFO: Implementation = Implementation(
    name=os.environ.get("AGENT_NAME", "EPF-agent"),
    title=os.environ.get("AGENT_TITLE", "EPF Agent"),
    version=os.environ.get("AGENT_VERSION", "1.0.0")
    )

def get_agent_models() -> list[dict[str, str]]:
    agent_models: list[dict[str, str]] = []
    for model in MODELS:
        agent_models.append(model.as_dict())
    return agent_models

async def create_agent_provider(redis_saver: AsyncRedisSaver, redis_store: AsyncRedisStore, connection_string: str, search_mcp: MCPAdapter) -> EPFAgentProvider:
    await redis_saver.setup()
    await redis_store.setup()
    search_tools: list[BaseTool] = await list_tools(mcp=search_mcp)
    redis = RedisConnectionFactory.get_async_redis_connection(connection_string)
    redis_cache = RedisCache(redis=redis)
    return EPFAgentProvider(checkpointer=redis_saver, store=redis_store, cache=redis_cache, search_tools=search_tools)

def create_local_agent_provider() -> EPFAgentProvider:
    return EPFAgentProvider(checkpointer=InMemorySaver(), store=InMemoryStore(), cache=InMemoryCache(), search_tools=[])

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

class EPFBaseAgentServer(Agent):
    def __init__(
            self,
            connection: AgentSideConnection,
            mcp: MCPAdapter,
            path: str,
            agents: List[EPFBaseAgent],
        ) -> None:
        self._connection: AgentSideConnection = connection
        self._mcp: MCPAdapter = mcp
        self._path: str = path
        if not self._path.endswith("/"):
            self._path = self._path + "/"
        self._agents: List[EPFBaseAgent] = []
        for agent in agents:
            self._agents.append(agent)
        self._acp_agent: Agent = None
        self._client: EPFAgentClient = None
        self._sessions: dict[str, EPFAgentSession] = {}
        self._new_session: EPFAgentSession = None

    async def delete_session(self, session_id: str, **kwargs: Any) -> DeleteSessionResponse:
        set_session_id(session_id=session_id)
        response = await self._acp_agent.delete_session(session_id=session_id, kwargs=kwargs)
        self._sessions.pop(session_id)
        return response

    async def archive_session(self, session_id: str, **kwargs: Any) -> ArchiveSessionResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.archive_session(session_id=session_id, kwargs=kwargs)

    async def unarchive_session(self, session_id: str, **kwargs: Any) -> UnarchiveSessionResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.unarchive_session(session_id=session_id, kwargs=kwargs)

    async def session_status(self, session_id: str, **kwargs: Any) -> SessionStatusResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.session_status(session_id=session_id, kwargs=kwargs)

    async def session_options(
        self, cwd: str, additional_directories: list[str] | None = None, session_id: str | None = None, **kwargs: Any
    ) -> SessionOptionsResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.session_options(cwd=cwd, additional_directories=additional_directories, session_id=session_id, kwargs=kwargs)

    async def set_session_title(self, session_id: str, title: str, **kwargs: Any) -> SetSessionTitleResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.set_session_title(session_id=session_id, title=title, kwargs=kwargs)

    async def auth_status(self, **kwargs: Any) -> AuthStatusResponse:
        return await self._acp_agent.auth_status(kwargs=kwargs)

    async def list_providers(self, **kwargs: Any) -> ListProvidersResponse:
        return await self._acp_agent.list_providers(kwargs=kwargs)

    async def set_provider(
        self,
        provider_id: str,
        api_type: Literal["anthropic"]
        | Literal["openai"]
        | Literal["azure"]
        | Literal["vertex"]
        | Literal["bedrock"]
        | str,
        base_url: str,
        headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> SetProviderResponse:
        return await self._acp_agent.set_provider(provider_id=provider_id, api_type=api_type, base_url=base_url, headers=headers, kwargs=kwargs)

    async def disable_provider(self, provider_id: str, **kwargs: Any) -> DisableProviderResponse:
        return await self._acp_agent.disable_provider(provider_id=provider_id, kwargs=kwargs)

    async def logout(self, **kwargs: Any) -> LogoutResponse:
        return await self._acp_agent.logout(kwargs=kwargs)

    async def notify_mcp(
        self, server_id: str, request_id: str, method: str, params: dict[str, Any] | None = None, **kwargs: Any
    ) -> None:
        return await self._acp_agent.notify_mcp(server_id=server_id, request_id=request_id, method=method, params=params, kwargs=kwargs)

    async def initialize(
        self,
        protocol_version: int,
        client_capabilities: ClientCapabilities | None = None,
        client_info: Implementation | None = None,
        **kwargs: Any,
    ) -> InitializeResponse:
        response = await self._acp_agent.initialize(protocol_version=protocol_version, client_capabilities=client_capabilities, client_info=client_info, kwargs=kwargs)
        self._client = EPFAgentClient(protocol_version=protocol_version, client_capabilities=client_capabilities, client_info=client_info)
        response.agent_info = AGENT_INFO
        return response

    async def new_session(
        self,
        cwd: str,
        additional_directories: list[str] | None = None,
        mcp_servers: list[HttpMcpServer | SseMcpServer | AcpMcpServer | McpServerStdio] | None = None,
        system_prompt: SystemPrompt | None = None,
        config_options: list[InitialSessionConfigOption1 | InitialSessionConfigOption2] | None = None,
        **kwargs: Any,
    ) -> NewSessionResponse:
        self._new_session = EPFAgentSession(cwd=cwd, session_id="", mcp_servers=mcp_servers, additional_directories=additional_directories, system_prompt=system_prompt, config_options=config_options)
        response = await self._acp_agent.new_session(cwd=cwd, additional_directories=additional_directories, mcp_servers=mcp_servers, system_prompt=system_prompt, config_options=config_options, kwargs=kwargs)
        set_session_id(session_id=response.session_id)
        self._sessions[response.session_id] = EPFAgentSession(cwd=cwd, session_id=response.session_id, mcp_servers=mcp_servers, additional_directories=additional_directories, system_prompt=system_prompt, config_options=config_options)
        return response

    async def load_session(
        self,
        cwd: str,
        session_id: str,
        mcp_servers: list[HttpMcpServer | SseMcpServer | AcpMcpServer | McpServerStdio] | None = None,
        additional_directories: list[str] | None = None,
        system_prompt: SystemPrompt | None = None,
        config_options: list[InitialSessionConfigOption1 | InitialSessionConfigOption2] | None = None,
        **kwargs: Any,
    ) -> LoadSessionResponse | None:
        set_session_id(session_id=session_id)
        self._sessions[session_id] = EPFAgentSession(cwd=cwd, session_id=session_id, mcp_servers=mcp_servers, additional_directories=additional_directories, system_prompt=system_prompt, config_options=config_options)
        return await self._acp_agent.load_session(cwd=cwd, session_id=session_id, mcp_servers=mcp_servers, additional_directories=additional_directories, system_prompt=system_prompt, config_options=config_options, kwargs=kwargs)

    async def list_sessions(
        self,
        cwd: str | None = None,
        cursor: str | None = None,
        archived: Literal["exclude"] | Literal["include"] | Literal["only"] | str | None = None,
        **kwargs: Any,
    ) -> ListSessionsResponse:
        return await self._acp_agent.list_sessions(cwd=cwd, cursor=cursor, archived=archived, kwargs=kwargs)

    async def set_session_mode(self, session_id: str, mode_id: str, **kwargs: Any) -> SetSessionModeResponse | None:
        set_session_id(session_id=session_id)
        return await self._acp_agent.set_session_mode(session_id=session_id, mode_id=mode_id, kwargs=kwargs)

    async def set_config_option(
        self, config_id: str, session_id: str, value: str | bool, **kwargs: Any
    ) -> SetSessionConfigOptionResponse | None:
        set_session_id(session_id=session_id)
        return await self._acp_agent.set_config_option(config_id=config_id, session_id=session_id, value=value, kwargs=kwargs)

    async def authenticate(self, method_id: str, **kwargs: Any) -> AuthenticateResponse | None:
        return await self._acp_agent.authenticate(method_id=method_id, kwargs=kwargs)

    async def prompt(
        self,
        session_id: str,
        prompt: list[
            TextContentBlock
            | ImageContentBlock
            | AudioContentBlock
            | ResourceContentBlock
            | EmbeddedResourceContentBlock
        ],
        **kwargs: Any,
    ) -> PromptResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.prompt(session_id=session_id, prompt=prompt, kwargs=kwargs)

    async def fork_session(
        self,
        session_id: str,
        cwd: str,
        cursor_id: str | None = None,
        additional_directories: list[str] | None = None,
        mcp_servers: list[HttpMcpServer | SseMcpServer | AcpMcpServer | McpServerStdio] | None = None,
        system_prompt: SystemPrompt | None = None,
        config_options: list[InitialSessionConfigOption1 | InitialSessionConfigOption2] | None = None,
        **kwargs: Any,
    ) -> ForkSessionResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.fork_session(session_id=session_id, cwd=cwd, cursor_id=cursor_id, additional_directories=additional_directories, mcp_servers=mcp_servers, system_prompt=system_prompt, config_options=config_options, kwargs=kwargs)

    async def resume_session(
        self,
        session_id: str,
        cwd: str,
        additional_directories: list[str] | None = None,
        mcp_servers: list[HttpMcpServer | SseMcpServer | AcpMcpServer | McpServerStdio] | None = None,
        system_prompt: SystemPrompt | None = None,
        config_options: list[InitialSessionConfigOption1 | InitialSessionConfigOption2] | None = None,
        **kwargs: Any,
    ) -> ResumeSessionResponse:
        set_session_id(session_id=session_id)
        return await self._acp_agent.resume_session(session_id=session_id, cwd=cwd, additional_directories=additional_directories, mcp_servers=mcp_servers, system_prompt=system_prompt, config_options=config_options, kwargs=kwargs)

    async def close_session(self, session_id: str, **kwargs: Any) -> CloseSessionResponse | None:
        set_session_id(session_id=session_id)
        return await self._acp_agent.close_session(session_id=session_id, kwargs=kwargs)

    async def cancel(self, session_id: str, **kwargs: Any) -> None:
        set_session_id(session_id=session_id)
        return await self._acp_agent.cancel(session_id=session_id, kwargs=kwargs)

    async def ext_method(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method in {"skills/list", "skill/list"}:
            return await self.list_skills(params=params)
        return await self._acp_agent.ext_method(method=method, params=params)

    async def ext_notification(self, method: str, params: dict[str, Any]) -> None:
        return await self._acp_agent.ext_notification(method=method, params=params)

    def on_connect(self, conn: Client) -> None:
        self._acp_agent.on_connect(conn=conn)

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

    def _get_agent(self, session_context: AgentSessionContext) -> EPFBaseAgent:
        for agent in self._agents:
            if agent.get_mode().id == session_context.mode:
                return agent
        raise ValueError(f"Agent mode {session_context.mode} not found.")

    def create_agent_session(self, session_context: AgentSessionContext) -> CompiledStateGraph:
        agent = self._get_agent(session_context=session_context)
        context = EPFAgentSessionContext(connection=self._connection, session_context=session_context, session=self._new_session, client=self._client)
        return agent.create_session(context=context)

    def create_code_agent_session(self, session_context: AgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        agent = self._get_agent(session_context=session_context)
        context = EPFAgentSessionContext(connection=self._connection, session_context=session_context, session=self._new_session, client=self._client)
        return agent.create_code_session(context=context)

class EPFAgentServer(EPFBaseAgentServer):
    def __init__(
        self,
        connection: AgentSideConnection,
        mcp: MCPAdapter,
        path: str,
        agents: List[EPFBaseAgent],
        modes: SessionModeState,
        models: list[dict[str, str]]
    ):
        super().__init__(connection=connection, mcp=mcp, path=path, agents=agents)
        self._acp_agent: Agent = AgentServerACP(agent=self.create_agent_session, modes=modes, models=models, load_sessions=True)

class EPFBaseAgentFactory:
    def __init__(self,
        mcp: MCPAdapter,
        provider: EPFAgentProvider,
        tools: list[BaseTool],
        skills: list[Skill],
        prompts: list[Prompt],
        prompt_results: dict[str, GetPromptResult]):
        self._mcp: MCPAdapter = mcp
        self._provider = provider
        self._tools: list[BaseTool] = tools
        self._skills: list[Skill] = skills
        self._prompts: list[Prompt] = prompts
        self._prompt_results: dict[str, GetPromptResult] = prompt_results

    def get_agent_tools(self, agent_name: str) -> list[BaseTool]:
        agent_tools: list[BaseTool] = []
        for tool in self._tools:
            agent = tool.metadata.get(AGENT, "")
            if agent == "" or agent == agent_name:
                agent_tools.append(tool)
        return agent_tools

    def init_agent_modes(self, agents: List[EPFAgent]) -> List[SessionMode]:
        modes: List[SessionMode] = []
        for agent in agents:
            modes.append(agent.get_mode())
        return modes

    @abstractmethod
    def create_agent(self, prompt: Prompt, prompt_result: GetPromptResult) -> EPFBaseAgent:
        pass

    @abstractmethod
    def create_agent_server(self, connection: AgentSideConnection, mcp: MCPAdapter, path: str, agents: List[EPFBaseAgent], modes: SessionModeState, models: list[dict[str, str]]):
        pass

    def create_supervisor_agent(self, supervisor_prompt: Prompt, agents: List[EPFBaseAgent]) -> EPFSupervisorAgent:
        agent_name = supervisor_prompt.name
        agent_tools = self.get_agent_tools(agent_name=agent_name)
        supervisor_prompt_result = self._prompt_results.get(supervisor_prompt.name)
        supervisor_agent = EPFSupervisorAgent(
            prompt=supervisor_prompt,
            prompt_result=supervisor_prompt_result,
            agents=agents,
            tools=agent_tools,
            skills=self._skills,
            provider=self._provider)
        return supervisor_agent

    def create_agents(self, supervisor_prompt: Prompt, agent_prompts: list[Prompt]) -> List[EPFBaseAgent]:
        sub_agents: List[EPFBaseAgent] = []
        for agent_prompt in agent_prompts:
            agent_prompt_result = self._prompt_results.get(agent_prompt.name)
            agent = self.create_agent(prompt=agent_prompt, prompt_result=agent_prompt_result)
            sub_agents.append(agent)
        supervisor_agent = self.create_supervisor_agent(supervisor_prompt=supervisor_prompt, agents=sub_agents)
        agents: List[EPFBaseAgent] = [
            supervisor_agent
        ]
        for sub_agent in sub_agents:
            agents.append(sub_agent)
        return agents

    def create_agent_connection(self, connection: AgentSideConnection) -> Agent:
        supervisor_prompt: Prompt = None
        for prompt in self._prompts:
            type: str = prompt.meta.get(AGENT_TYPE, "")
            if type == SUPERVISOR_AGENT:
                supervisor_prompt = prompt
        agent_prompts: list[Prompt] = []
        for prompt in self._prompts:
            supervisor = prompt.meta.get(SUPERVISOR_AGENT, "")
            if(supervisor == supervisor_prompt.name):
                agent_prompts.append(prompt)
        agents = self.create_agents(supervisor_prompt=supervisor_prompt, agent_prompts=agent_prompts)
        default_agent_mode = agents[0].get_mode()
        agent_modes = self.init_agent_modes(agents=agents)
        models = get_agent_models()
        modes = SessionModeState(current_mode_id=default_agent_mode.id, available_modes=agent_modes)
        return self.create_agent_server(connection=connection, mcp=self._mcp, path="", agents=agents, modes=modes, models=models)

class EPFAgentFactory(EPFBaseAgentFactory):
    def __init__(self,
        mcp: MCPAdapter,
        provider: EPFAgentProvider,
        tools: list[BaseTool],
        skills: list[Skill],
        prompts: list[Prompt],
        prompt_results: dict[str, GetPromptResult]):
        super().__init__(mcp=mcp, provider=provider, tools=tools, skills=skills, prompts=prompts, prompt_results=prompt_results)

    def create_agent(self, prompt: Prompt, prompt_result: GetPromptResult) -> EPFBaseAgent:
        agent_name = prompt.name
        agent_tools = self.get_agent_tools(agent_name=agent_name)
        check_agent: EPFCheckAgent = None
        if agent_name == PLAN_AGENT:
            return EPFPlanAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=self._skills, provider=self._provider)
        elif agent_name == DO_AGENT:
            if check_agent is None:
                check_agent = EPFCheckAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=self._skills, provider=self._provider)
            return EPFDoAgent(check_agent=check_agent, prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=self._skills, provider=self._provider)
        elif agent_name == CHECK_AGENT:
            if check_agent is None:
                check_agent = EPFCheckAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=self._skills, provider=self._provider)
            return check_agent
        elif agent_name == ACTION_AGENT:
            return EPFActionAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=self._skills, provider=self._provider)
        return EPFAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, skills=self._skills, provider=self._provider)

    def create_agent_server(self, connection: AgentSideConnection, mcp: MCPAdapter, path: str, agents: List[EPFBaseAgent], modes: SessionModeState, models: list[dict[str, str]]):
        return EPFAgentServer(connection=connection, mcp=mcp, path=path, agents=agents, modes=modes, models=models)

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