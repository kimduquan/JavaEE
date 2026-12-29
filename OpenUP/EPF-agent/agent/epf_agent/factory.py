from typing import List

from fastmcp import Skill
from langchain.mcp import MCPAdapter
from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt
from acp.agent.connection import AgentSideConnection
from acp.schema import SessionModeState

from base import EPFBaseAgent
from epf_agent.agents.action import EPFActionAgent
from epf_agent.agents.check import EPFCheckAgent
from epf_agent.agents.do import EPFDoAgent
from epf_agent.agents.plan import EPFPlanAgent
from epf_agent.constant import ACTION_AGENT, CHECK_AGENT, DO_AGENT, PLAN_AGENT
from epf_agent.epf_agent import EPFAgent, EPFSupervisorAgent
from epf_agent.server import EPFAgentServer
from factory import EPFBaseAgentFactory
from provider import EPFAgentProvider
from util import list_tools, read_skills


class EPFAgentFactory(EPFBaseAgentFactory):
    def __init__(self,
        mcp: MCPAdapter,
        provider: EPFAgentProvider,
        tools: list[BaseTool],
        skills: list[Skill],
        prompts: list[Prompt],
        prompt_results: dict[str, GetPromptResult]):
        super().__init__(mcp=mcp, provider=provider, tools=tools, skills=skills, prompts=prompts, prompt_results=prompt_results)

    def create_agent(self, agent_name: str, prompt: Prompt, prompt_result: GetPromptResult, agent_tools: list[BaseTool]) -> EPFBaseAgent:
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

    def create_agent_server(self, connection: AgentSideConnection, mcp: MCPAdapter, path: str, agents: List[EPFBaseAgent], default_agent: EPFBaseAgent, modes: SessionModeState, models: list[dict[str, str]]):
        return EPFAgentServer(connection=connection, mcp=mcp, path=path, agents=agents, default_agent=default_agent, modes=modes, models=models)

    def create_supervisor_agent(self, supervisor_prompt: Prompt, supervisor_prompt_result: GetPromptResult, agents: List[EPFBaseAgent], agent_tools: list[BaseTool]) -> EPFBaseAgent:
        return EPFSupervisorAgent(prompt=supervisor_prompt, prompt_result=supervisor_prompt_result, agents=agents, tools=agent_tools, skills=self._skills, provider=self._provider)

async def create_agent_factory(mcp: MCPAdapter, provider: EPFAgentProvider) -> EPFAgentFactory:
    tools: list[BaseTool] = await list_tools(mcp=mcp)
    skills: list[Skill] = await read_skills(mcp=mcp)
    prompts: list[Prompt] = await mcp.client.list_prompts()
    prompt_results: dict[str, GetPromptResult] = {}
    for prompt in prompts:
        prompt_result = await mcp.client.get_prompt(name=prompt.name)
        prompt_results[prompt.name] = prompt_result
    return EPFAgentFactory(mcp=mcp, provider=provider, tools=tools, skills=skills, prompts=prompts, prompt_results=prompt_results)