from typing import Any, List
from acp import Agent
from deepagents import AsyncSubAgent, CompiledSubAgent, SubAgent
from deepagents_acp.server import AgentSessionContext
from deepagents_code.agent import create_cli_agent
from fastmcp import Skill
from langchain.chat_models import BaseChatModel
from langchain.mcp.adapter import MCPAdapter
from langchain.tools import BaseTool
from langgraph.pregel import Pregel
from langgraph.store.base import BaseStore
from acp.agent.connection import AgentSideConnection
from deepagents_code.acp import AgentServerACP
from mcp_types import GetPromptResult, Prompt
from main import EPFAgent, EPFAgentBackend, EPFAgentProvider, EPFAgentSessionContext, EPFBaseAgent, EPFBaseAgentFactory, EPFBaseAgentServer, SubAgentType, get_session_id, list_tools, read_skills
from deepagents.backends.protocol import ExecuteResponse, SandboxBackendProtocol
from acp.schema import SessionModeState

CODE_PLAN_AGENT = "plan"
CODE_BUILD_AGENT = "build"
class EPFCodeAgentBackend(EPFAgentBackend, SandboxBackendProtocol):

    def __init__(self, context: EPFAgentSessionContext):
        super().__init__(context=context)

    async def aexecute(
            self,
            command: str,
            *,
            timeout: int | None = None,
        ) -> ExecuteResponse:
        pass

class EPFCodeAgent(EPFBaseAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, provider=provider)
        self._mcp_tools: list[BaseTool] = mcp_tools

    def get_mcp_tools(self):
        return self._mcp_tools

    def get_backend(self, context: EPFAgentSessionContext) -> SandboxBackendProtocol:
        return EPFCodeAgentBackend(context=context)

    def get_rubric_model(self, session_context: AgentSessionContext) -> BaseChatModel:
        return self.get_model(model=session_context.model)

    def get_tools(self, context: EPFAgentSessionContext, backend: EPFCodeAgentBackend) -> list[BaseTool]:
        tools: list[BaseTool] = []
        tools.extend(self._tools)
        tools.extend(self._mcp_tools)
        return tools

    def create_code_session(self, context: EPFAgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        model = self.get_model(model=context.session_context.model)
        tools = self.get_tools()
        mcp_tools = self.get_mcp_tools()
        sandbox_backend = self.get_backend(session_context=context.session_context)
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

class EPFCodeBuildAgent(EPFCodeAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, mcp_tools=mcp_tools, provider=provider)

class EPFCodePlanAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="SubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, mcp_tools=mcp_tools, provider=provider)

class EPFCodeSupervisorAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, mcp_tools=mcp_tools, provider=provider)

    def create_sub_agents(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None:
        return None

class EPFCodeAgentServer(EPFBaseAgentServer):
    def __init__(self, connection: AgentSideConnection, mcp: MCPAdapter,path: str, agents: list[EPFBaseAgent], modes: SessionModeState, models: list[dict[str, str]], store: BaseStore):
        super().__init__(connection=connection, mcp=mcp, path=path, agents=agents)
        self._acp_agent = AgentServerACP(self.create_code_agent_session, modes, models, True, store)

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
        return EPFCodeAgent(prompt=prompt, prompt_result=prompt_result, tools=agent_tools, mcp_tools=self._mcp_tools, provider=self._provider)

    def create_agent_server(self, connection: AgentSideConnection, mcp: MCPAdapter, path: str, agents: List[EPFBaseAgent], modes: SessionModeState, models: list[dict[str, str]]):
        store = self._provider.get_store()
        return EPFCodeAgentServer(connection=connection, agents=agents, modes=modes, models=models, store=store)

async def create_code_agent_factory(mcp: MCPAdapter, provider: EPFAgentProvider) -> EPFCodeAgentFactory:
    tools: list[BaseTool] = await list_tools(mcp=mcp)
    skills: list[Skill] = await read_skills(mcp=mcp)
    prompts: list[Prompt] = await mcp.client.list_prompts()
    prompt_results: dict[str, GetPromptResult] = {}
    for prompt in prompts:
        prompt_result = await mcp.client.get_prompt(name=prompt.name)
        prompt_results[prompt.name] = prompt_result
    return EPFCodeAgentFactory(mcp=mcp, provider=provider, tools=tools, mcp_tools=[], skills=skills, prompts=prompts, prompt_results=prompt_results)