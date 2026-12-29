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
from code_agent.code_agent import EPFCodeAgent, EPFCodeSupervisorAgent
from code_agent.constant import CODE_BUILD_AGENT, CODE_PLAN_AGENT
from code_agent.server import EPFCodeAgentServer
from factory import EPFBaseAgentFactory
from provider import EPFAgentProvider
from util import list_tools, read_skills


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

    def create_agent(self, agent_name: str, prompt: Prompt, prompt_result: GetPromptResult, agent_tools: list[BaseTool]) -> EPFBaseAgent:
        if CODE_PLAN_AGENT == agent_name:
            return EPFCodePlanAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)
        elif CODE_BUILD_AGENT == agent_name:
            return EPFCodeBuildAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)
        return EPFCodeAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)

    def create_agent_server(self, connection: AgentSideConnection, mcp: MCPAdapter, path: str, agents: List[EPFBaseAgent], default_agent: EPFBaseAgent, modes: SessionModeState, models: list[dict[str, str]]):
        store = self._provider.get_store()
        return EPFCodeAgentServer(connection=connection, mcp=mcp, path=path, agents=agents, default_agent=default_agent, store=store)

    def create_supervisor_agent(self, supervisor_prompt: Prompt, supervisor_prompt_result: GetPromptResult, agents: List[EPFBaseAgent], agent_tools: list[BaseTool]) -> EPFBaseAgent:
        return EPFCodeSupervisorAgent(prompt=supervisor_prompt, prompt_result=supervisor_prompt_result, agents=agents, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)

async def create_code_agent_factory(mcp: MCPAdapter, provider: EPFAgentProvider) -> EPFCodeAgentFactory:
    tools: list[BaseTool] = await list_tools(mcp=mcp)
    skills: list[Skill] = await read_skills(mcp=mcp)
    prompts: list[Prompt] = await mcp.client.list_prompts()
    prompt_results: dict[str, GetPromptResult] = {}
    for prompt in prompts:
        prompt_result = await mcp.client.get_prompt(name=prompt.name)
        prompt_results[prompt.name] = prompt_result
    return EPFCodeAgentFactory(mcp=mcp, provider=provider, tools=tools, mcp_tools=[], skills=skills, prompts=prompts, prompt_results=prompt_results)