from contextvars import ContextVar
from acp.schema import (
    AcpMcpServer,
    HttpMcpServer,
    InitialSessionConfigOption1,
    InitialSessionConfigOption2,
    McpServerStdio,
    SseMcpServer,
    SystemPrompt,
)
from deepagents_acp.server import AgentSessionContext
from acp.agent.connection import AgentSideConnection

from client import EPFAgentClient


SESSION_ID: ContextVar[str] = ContextVar("SESSION_ID", default=None)

def get_session_id() -> str:
    return SESSION_ID.get("")

def set_session_id(session_id: str):
    SESSION_ID.set(session_id)

class EPFAgentSessionContext:
    def __init__(self, connection: AgentSideConnection, session_context: AgentSessionContext, session: EPFAgentSession, client: EPFAgentClient):
        self.connection: AgentSideConnection = connection
        self.session_context: AgentSessionContext = session_context
        self.session: EPFAgentSession = session
        self.client: EPFAgentClient = client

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