from abc import abstractmethod
from typing import List
from acp import Agent
from fastmcp import Skill
from langchain.mcp import MCPAdapter
from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt
from acp.agent.connection import AgentSideConnection
from acp.schema import (
    SessionMode,
    SessionModeState,
)

from base import EPFBaseAgent, get_agent_models
from constant import AGENT, AGENT_TYPE, SUPERVISOR_AGENT
from epf_agent.agents.action import EPFActionAgent
from epf_agent.agents.check import EPFCheckAgent
from epf_agent.agents.do import EPFDoAgent
from epf_agent.agents.plan import EPFPlanAgent
from epf_agent.constant import ACTION_AGENT, CHECK_AGENT, DO_AGENT, PLAN_AGENT
from epf_agent.epf_agent import EPFAgent, EPFSupervisorAgent
from provider import EPFAgentProvider
from server import EPFAgentServer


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

    def init_agent_modes(self, agents: List[EPFBaseAgent]) -> List[SessionMode]:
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

    @abstractmethod
    def create_supervisor_agent(self, supervisor_prompt: Prompt, supervisor_prompt_result: GetPromptResult, agents: List[EPFBaseAgent], agent_tools: list[BaseTool]) -> EPFBaseAgent:
        pass

    def create_agents(self, supervisor_prompt: Prompt, agent_prompts: list[Prompt]) -> List[EPFBaseAgent]:
        sub_agents: List[EPFBaseAgent] = []
        for agent_prompt in agent_prompts:
            agent_prompt_result = self._prompt_results.get(agent_prompt.name)
            agent = self.create_agent(prompt=agent_prompt, prompt_result=agent_prompt_result)
            sub_agents.append(agent)
        supervisor_name = supervisor_prompt.name
        supervisor_tools = self.get_agent_tools(agent_name=supervisor_name)
        supervisor_prompt_result = self._prompt_results.get(supervisor_prompt.name)
        supervisor_agent = self.create_supervisor_agent(supervisor_prompt=supervisor_prompt, supervisor_prompt_result=supervisor_prompt_result, agents=sub_agents, agent_tools=supervisor_tools)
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

    def create_supervisor_agent(self, supervisor_prompt: Prompt, supervisor_prompt_result: GetPromptResult, agents: List[EPFBaseAgent], agent_tools: list[BaseTool]) -> EPFBaseAgent:
        return EPFSupervisorAgent(prompt=supervisor_prompt, prompt_result=supervisor_prompt_result, agents=agents, tools=agent_tools, skills=self._skills, provider=self._provider)