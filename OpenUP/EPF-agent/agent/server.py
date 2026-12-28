from typing import Any, List, Literal
from acp import Agent, Client
from deepagents_acp.server import AgentServerACP, AgentSessionContext
from langchain.mcp import MCPAdapter
from langgraph.pregel import Pregel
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
    SessionModeState,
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
from langgraph.graph.state import CompiledStateGraph
from acp.agent.connection import AgentSideConnection

from base import EPFBaseAgent
from client import EPFAgentClient
from config import AGENT_INFO
from session import EPFAgentSession, EPFAgentSessionContext, set_session_id
from util import read_skills


class EPFBaseAgentServer(Agent):
    def __init__(
            self,
            agent_info: Implementation,
            connection: AgentSideConnection,
            mcp: MCPAdapter,
            path: str,
            agents: List[EPFBaseAgent],
        ) -> None:
        self._agent_info: Implementation = agent_info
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
        response.agent_info = self._agent_info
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
        super().__init__(agent_info=AGENT_INFO, connection=connection, mcp=mcp, path=path, agents=agents)
        self._acp_agent: Agent = AgentServerACP(agent=self.create_agent_session, modes=modes, models=models, load_sessions=True)