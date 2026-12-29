from typing import List
from fastmcp import Skill
from langchain.mcp import MCPAdapter
from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt
from acp.agent.connection import AgentSideConnection
from acp.schema import SessionModeState

from base import EPFBaseAgent
from code_agent.agents.build import EPFCodeBuildAgent
from code_agent.agents.plan import EPFCodePlanAgent
from code_agent.code_agent import EPFCodeAgent
from code_agent.constant import CODE_BUILD_AGENT, CODE_PLAN_AGENT
from code_agent.server import EPFCodeAgentServer
from factory import EPFBaseAgentFactory
from provider import EPFAgentProvider


class EPFCodeAgentFactory(EPFBaseAgentFactory):
    def __init__(self,
        mcp: MCPAdapter,
        provider: EPFAgentProvider,
        tools: list[BaseTool],
        mcp_tools: list[BaseTool],
        skills: list[Skill],
        prompts: list[Prompt],
        prompt_results: dict[str, GetPromptResult]):
        super().__init__(mcp=mcp, provider=provider, tools=tools, skills=skills, prompts=prompts, prompt_results=prompt_results)
        self._mcp_tools: list[BaseTool] = mcp_tools

    def create_agent(self, prompt: Prompt, prompt_result: GetPromptResult) -> EPFBaseAgent:
        agent_name = prompt.name
        agent_tools = self.get_agent_tools(agent_name=agent_name)
        if CODE_PLAN_AGENT == agent_name:
            return EPFCodePlanAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)
        elif CODE_BUILD_AGENT == agent_name:
            return EPFCodeBuildAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)
        return EPFCodeAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)

    def create_agent_server(self, connection: AgentSideConnection, mcp: MCPAdapter, path: str, agents: List[EPFBaseAgent], modes: SessionModeState, models: list[dict[str, str]]):
        store = self._provider.get_store()
        return EPFCodeAgentServer(connection=connection, agents=agents, modes=modes, models=models, store=store)