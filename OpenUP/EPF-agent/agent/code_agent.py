from typing import Any, List
from acp import Agent
from deepagents.backends import CompositeBackend
from deepagents_acp.server import AgentSessionContext
from deepagents_code.agent import create_cli_agent
from langchain.chat_models import BaseChatModel
from langchain.tools import BaseTool
from langgraph.pregel import Pregel
from langgraph.store.base import BaseStore
from acp.agent.connection import AgentSideConnection
from deepagents_code.acp import AgentServerACP
from main import EPFAgent, EPFAgentClient, EPFAgentProvider, EPFAgentSession, EPFAgentSessionContext, EPFBaseAgentServer, get_session_id
from deepagents.backends.protocol import SandboxBackendProtocol
from acp.schema import SessionModeState

CODE_PLAN_AGENT = "plan"
CODE_BUILD_AGENT = "build"

class EPFCodeAgentSessionContext(EPFAgentSessionContext):
    def __init__(self, connection: AgentSideConnection, session_context: AgentSessionContext, session: EPFAgentSession, client: EPFAgentClient, session_backend: CompositeBackend):
        super().__init__(connection=connection, session_context=session_context, session=session, client=client)
        self._session_backend: CompositeBackend = session_backend

    def get_session_backend(self) -> CompositeBackend:
        return self._session_backend

class EPFCodeAgent:
    def __init__(self, model: BaseChatModel, system_prompt: str, tools: list[BaseTool], mcp_tools: list[BaseTool], rubric_model: BaseChatModel, provider: EPFAgentProvider):
        self._model: BaseChatModel = model
        self._tools: list[BaseTool] = tools
        self._mcp_tools: list[BaseTool] = mcp_tools
        self._agent_session_contexts: dict[str, EPFCodeAgentSessionContext] = {}
        self._system_prompt: str = system_prompt
        self._rubric_model: BaseChatModel = rubric_model
        self._provider: EPFAgentProvider = provider

    def get_model(self, session_context: AgentSessionContext) -> BaseChatModel:
        return self._model

    def get_system_prompt(self) -> str:
        return self._system_prompt

    def get_tools(self):
        return self._tools

    def get_mcp_tools(self):
        return self._mcp_tools

    def get_sandbox_backend(self, session_context: AgentSessionContext) -> SandboxBackendProtocol:
        return None

    def get_rubric_model(self, session_context: AgentSessionContext) -> BaseChatModel:
        return self._rubric_model

    def get_provider(self) -> EPFAgentProvider:
        return self._provider

    def create_agent_session(self, session_context: AgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        model = self.get_model(session_context=session_context)
        tools = self.get_tools()
        mcp_tools = self.get_mcp_tools()
        sandbox_backend = self.get_sandbox_backend(session_context=session_context)
        system_prompt = self.get_system_prompt()
        rubric_model = self.get_rubric_model(session_context=session_context)
        provider = self.get_provider()
        checkpointer = provider.get_checkpointer()
        store = provider.get_store()
        session_id = get_session_id()
        assistant_id = session_id
        graph, session_backend = create_cli_agent(
            model=model,
            assistant_id=assistant_id,
            tools=tools,
            mcp_tools=mcp_tools,
            sandbox=sandbox_backend,
            system_prompt=system_prompt,
            rubric_model=rubric_model,
            checkpointer=checkpointer,
            store=store,
            cwd=session_context.cwd
            )
        agent_session_context = EPFCodeAgentSessionContext(session_context=session_context, session_backend=session_backend)
        self._agent_session_contexts[session_id] = agent_session_context
        return graph

class EPFCodeBuildAgent(EPFCodeAgent):
    pass

class EPFCodePlanAgent(EPFCodeAgent):
    pass

class EPFCodeAgentServer(EPFBaseAgentServer):
    def __init__(self, connection: AgentSideConnection, agents: list[EPFCodeAgent], modes: SessionModeState, models: list[dict[str, str]], store: BaseStore):
        super().__init__(connection=connection, agents=agents)
        self._acp_agent = AgentServerACP(self.create_agent_session, modes, models, True, store)
        self._agents: List[EPFCodeAgent] = []
        for agent in agents:
            self._agents.append(agent)

    def _get_agent(self, session_context: AgentSessionContext) -> EPFCodeAgent:
        for agent in self._agents:
            if agent.get_mode().id == session_context.mode:
                return agent
        raise ValueError(f"Agent mode {session_context.mode} not found.")

    def create_agent_session(self, session_context: AgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        agent = self._get_agent(session_context=session_context)
        context = EPFAgentSessionContext(connection=self._connection, session_context=session_context, session=self._new_session, client=self._client)
        return agent.create_agent_session(context=context)

class EPFCodeAgentFactory():
    def __init__(self, provider: EPFAgentProvider):
        self._provider: EPFAgentProvider = provider

    def create_agent_connection(self, connection: AgentSideConnection) -> Agent:
        store: BaseStore = self._provider.get_store()
        return EPFCodeAgentServer(connection=connection, store=store)