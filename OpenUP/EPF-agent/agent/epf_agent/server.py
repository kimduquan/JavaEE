from typing import List
from acp import Agent
from deepagents_acp.server import AgentServerACP
from langchain.mcp import MCPAdapter
from acp.schema import (
    SessionModeState,
)
from acp.agent.connection import AgentSideConnection

from base import EPFBaseAgent
from epf_agent.config import AGENT_INFO
from server import EPFBaseAgentServer


class EPFAgentServer(EPFBaseAgentServer):
    def __init__(
        self,
        connection: AgentSideConnection,
        mcp: MCPAdapter,
        path: str,
        agents: list[EPFBaseAgent],
        default_agent: EPFBaseAgent,
        modes: SessionModeState,
        models: list[dict[str, str]]
    ):
        super().__init__(agent_info=AGENT_INFO, connection=connection, mcp=mcp, path=path, agents=agents, default_agent=default_agent)
        self._acp_agent: Agent = AgentServerACP(agent=self.create_agent_session, modes=modes, models=models, load_sessions=True)