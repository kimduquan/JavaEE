from typing import Any
from deepagents import AsyncSubAgent, CompiledSubAgent, SubAgent
from deepagents_acp.server import AgentSessionContext
from deepagents_code.agent import create_cli_agent
from fastmcp import Skill
from langchain.chat_models import BaseChatModel
from langchain.tools import BaseTool
from langgraph.pregel import Pregel
from mcp_types import GetPromptResult, Prompt
from deepagents.backends.protocol import SandboxBackendProtocol

from backend import EPFAgentBackend, EPFAgentSandboxBackend
from base import EPFBaseAgent, SubAgentType
from constant import AGENT_MEMORY_FILE, AGENT_SKILLS_DIR
from provider import EPFAgentProvider
from session import EPFAgentSessionContext, get_session_id


class EPFCodeAgent(EPFBaseAgent):
    def __init__(self, sub_agent_type: SubAgentType, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, provider=provider)
        self._mcp_tools: list[BaseTool] = mcp_tools

    def get_mcp_tools(self):
        return self._mcp_tools

    def get_backend(self, context: EPFAgentSessionContext) -> SandboxBackendProtocol:
        return EPFAgentSandboxBackend(context=context)

    def get_rubric_model(self, session_context: AgentSessionContext) -> BaseChatModel:
        return self.get_model(model=session_context.model)

    def create_code_session(self, context: EPFAgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        model = self.get_model(model=context.session_context.model)
        tools = self.get_tools()
        mcp_tools = self.get_mcp_tools()
        sandbox_backend = self.get_backend(context=context)
        system_prompt = self.get_system_prompt()
        rubric_model = self.get_rubric_model(session_context=context.session_context)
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
            system_prompt=system_prompt.text,
            enable_shell=False,
            rubric_model=rubric_model,
            checkpointer=checkpointer,
            store=store,
            cwd=context.session_context.cwd
            )
        return graph

    def create_sub_agent_session(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> SubAgent | CompiledSubAgent | AsyncSubAgent:
        session = self.create_code_session(context=context)
        prompt = self.get_prompt()
        return CompiledSubAgent(name=prompt.name, description=prompt.description, runnable=session)

class EPFCodeSupervisorAgent(EPFCodeAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, agents: list[EPFBaseAgent], tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, mcp_tools=mcp_tools, provider=provider)
        self._memory: list[str] = [AGENT_MEMORY_FILE]
        self._skills_dirs: list[str] = [AGENT_SKILLS_DIR]
        self._agents: list[EPFBaseAgent] = []
        for agent in agents:
            self._agents.append(agent)

    def create_sub_agents(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None:
        sub_agents: list[SubAgent | CompiledSubAgent | AsyncSubAgent] = []
        for agent in self._agents:
            subagent: SubAgent | CompiledSubAgent | AsyncSubAgent = agent.create_sub_agent_session(context=context, backend=backend)
            sub_agents.append(subagent)
        return sub_agents