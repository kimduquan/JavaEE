from deepagents_code.acp import AgentServerACP
from langchain.mcp import MCPAdapter
from langgraph.store.base import BaseStore
from acp.agent.connection import AgentSideConnection
from acp.schema import SessionModeState

from base import EPFBaseAgent
from server import EPFBaseAgentServer


class EPFCodeAgentServer(EPFBaseAgentServer):
    def __init__(self, connection: AgentSideConnection, mcp: MCPAdapter,path: str, agents: list[EPFBaseAgent], modes: SessionModeState, models: list[dict[str, str]], store: BaseStore):
        super().__init__(connection=connection, mcp=mcp, path=path, agents=agents)
        self._acp_agent = AgentServerACP(self.create_code_agent_session, modes, models, True, store)