from typing import Any, Callable, List, Sequence
from deepagents import AsyncSubAgent, CompiledSubAgent, FilesystemPermission, SubAgent, create_deep_agent
from deepagents.backends import BackendProtocol, CompositeBackend
from deepagents_acp.server import AgentSessionContext
from fastmcp.skills.skill import Skill
from langchain.agents import AgentState
from langchain.chat_models import BaseChatModel
from langchain.messages import AnyMessage
from langchain.tools import ToolRuntime
from langchain_core.tools.base import BaseTool
from langchain_core.tools import StructuredTool
from langchain.agents.middleware.todo import Todo
from langchain_core.runnables import RunnableConfig, RunnablePassthrough
from mcp_types import GetPromptResult, Prompt
from deepagents.middleware.filesystem import _ALL_FS_TOOL_NAMES, _FILE_MUTATION_TOOLS, FilesystemMiddleware, FilesystemPermission
from langchain.agents.middleware import ContextEditingMiddleware, InterruptOnConfig, ModelRetryMiddleware, PIIMiddleware
from langchain.agents.middleware.types import (
    AgentMiddleware,
    AgentState
)
from langchain.agents.structured_output import AutoStrategy, ResponseFormat
from langgraph.graph.state import CompiledStateGraph

from backend import EPFAgentBackend
from base import EPFBaseAgent, SubAgentType
from config import DEBUG, LLM_BACKOFF_FACTOR, LLM_INITIAL_DELAY, LLM_MAX_DELAY, LLM_MAX_RETRIES, SEARCH_ENABLE
from constant import AGENT_MEMORY_FILE, AGENT_SKILLS_DIR
from epf_agent.constant import PLAN_CONFIG
from model import EPFAgentContext, EPFAgentResponse, EPFAgentState, EPFPlan, WriteRubricInput
from provider import EPFAgentProvider
from session import EPFAgentSessionContext


def get_rubic(input: dict[str, Any], config: RunnableConfig) -> Any | None:
    plan: EPFPlan | None = config["configurable"].get(PLAN_CONFIG)
    if plan:
        return plan.rubric
    return None

def get_todos(input: dict[str, Any], config: RunnableConfig) -> Any | None:
    plan: EPFPlan | None = config["configurable"].get(PLAN_CONFIG)
    if plan:
        return plan.todos
    return None

class EPFAgent(EPFBaseAgent):
    def __init__(self, sub_agent_type: SubAgentType, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__(sub_agent_type=sub_agent_type, prompt=prompt, prompt_result=prompt_result, tools=tools, provider=provider)
        self._middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = [
            ModelRetryMiddleware(max_retries=LLM_MAX_RETRIES, backoff_factor=LLM_BACKOFF_FACTOR, initial_delay=LLM_INITIAL_DELAY, max_delay=LLM_MAX_DELAY),
            PIIMiddleware(pii_type="credit_card"),
            ContextEditingMiddleware()
        ]
        self._interrupt_on: dict[str, bool | InterruptOnConfig] = {}
        self._memory: list[str] = [AGENT_MEMORY_FILE, "/" + self._name.upper() + ".md"]
        self._permissions: list[FilesystemPermission] = [FilesystemPermission(operations=["write"],paths=["/.agents/**"],mode="deny")]
        self._mcp_skills: List[Skill] = []
        for skill in skills:
            self._mcp_skills.append(skill)
        self._skills: List[str] = None
        self._skills_dirs: list[str] = [AGENT_SKILLS_DIR, ".agents/" + self._name.lower() + "/skills"]
        self._fs_read_tools: list[str] = []
        for fs_tool in _ALL_FS_TOOL_NAMES:
            if fs_tool not in _FILE_MUTATION_TOOLS:
                self._fs_read_tools.append(fs_tool)
        self._read_todos_tool: BaseTool = StructuredTool.from_function(
            name="read_todos",
            description="Use this tool to receive structured task list for your current work session.",
            func=self.read_todos,
            coroutine=self.aread_todos,
            infer_schema=False,
        )
        self._read_rubric_tool: BaseTool = StructuredTool.from_function(
            name="read_rubric",
            description="Use this tool to receive rubric for your current work session.",
            func=self.read_rubric,
            coroutine=self.aread_rubric,
            infer_schema=False,
        )
        self._write_rubric_tool: BaseTool = StructuredTool.from_function(
            name="write_rubric",
            description="Use this tool to write a rubric for your current work session.",
            func=self.write_rubric,
            coroutine=self.awrite_rubric,
            args_schema=WriteRubricInput,
            infer_schema=False,
        )

    def get_tools(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[BaseTool]:
        tools: list[BaseTool] = []
        tools.extend(self._tools)
        search_tools: list[BaseTool] = []
        if SEARCH_ENABLE:
            search_tools = self._provider.get_search_tools()
        else:
            search_tools = [
                StructuredTool.from_function(
                    name="fetch_url",
                    coroutine=backend.afetch_url,
                )
            ]
        tools.extend(search_tools)
        return tools

    def get_memory(self, session_context: AgentSessionContext) -> List[str]:
        return self._memory

    def get_interrupt_on(self, context: EPFAgentSessionContext) -> dict[str, bool | InterruptOnConfig]:
        interrupt_on: dict[str, bool | InterruptOnConfig] = self._interrupt_on.copy()
        if context.session_context.mode == self._mode.id:
            for file_mutation_tool in _FILE_MUTATION_TOOLS:
                interrupt_on[file_mutation_tool] = True
        return interrupt_on

    def read_skills(self, session_context: AgentSessionContext) -> List[str]:
        if self._skills is None:
            self._skills = self._skills_dirs.copy()
            path = session_context.cwd + "/" + AGENT_SKILLS_DIR
            for mcp_skill in self._mcp_skills:
                skill_path = mcp_skill.to_directory(path=(path + "/" + mcp_skill.name), overwrite=True)
                self._skills.append(skill_path)
        return self._skills

    def get_permissions(self) -> list[FilesystemPermission]:
        return self._permissions

    def get_middleware(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[AgentMiddleware[AgentState[Any], None, Any]]:
        middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = []
        middleware.append(FilesystemMiddleware(backend=backend, tools=self._fs_read_tools, permissions=self._permissions))
        middleware.extend(self._middleware)
        return middleware

    def get_response_format(self) -> ResponseFormat[EPFAgentResponse]:
        return AutoStrategy(schema=EPFAgentResponse)

    def get_backend(self, context: EPFAgentSessionContext, default: EPFAgentBackend) -> EPFAgentBackend:
        return CompositeBackend(default=default, routes={})

    def create_session(self, context: EPFAgentSessionContext) -> CompiledStateGraph:
        model: BaseChatModel = self.get_model(model=context.session_context.model)
        system_prompt = self.get_system_prompt()
        provider: EPFAgentProvider = self.get_provider()
        agent_backend: EPFAgentBackend = EPFAgentBackend(context=context)
        backend: BackendProtocol = self.get_backend(context=context, default=agent_backend)
        tools: list[BaseTool] = self.get_tools(context=context, backend=agent_backend)
        subagents: list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None = self.create_sub_agents(context=context, backend=agent_backend)
        memory: list[str] = self.get_memory(session_context=context.session_context)
        interrupt_on: dict[str, bool | InterruptOnConfig] = self.get_interrupt_on(context=context)
        prompt = self.get_prompt()
        middleware = self.get_middleware(context=context, backend=agent_backend)
        skills: list[str] = self.read_skills(session_context=context.session_context)
        permissions: list[FilesystemPermission] = self.get_permissions()
        response_format: ResponseFormat[EPFAgentResponse] = self.get_response_format()
        agent = create_deep_agent(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            middleware=middleware,
            subagents=subagents,
            skills=skills,
            memory=memory,
            permissions=permissions,
            backend=backend,
            interrupt_on=interrupt_on,
            response_format=response_format,
            state_schema=EPFAgentState,
            context_schema=EPFAgentContext,
            checkpointer=provider.get_checkpointer(),
            store=provider.get_store(),
            debug=DEBUG,
            name=prompt.name,
            cache=provider.get_cache()
            )
        return agent

    def create_sub_agent_session(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> SubAgent | CompiledSubAgent | AsyncSubAgent:
        if self._sub_agent_type == "SubAgent":
            prompt = self.get_prompt()
            skills = self.read_skills(session_context=context.session_context)
            middleware = self.get_middleware(context=context, backend=backend)
            model = self.get_model(model=context.session_context.model)
            tools = self.get_tools(context=context, backend=backend)
            return SubAgent(
                name=prompt.name,
                description=prompt.description,
                tools=tools,
                model=model,
                middleware=middleware,
                interrupt_on=self.get_interrupt_on(context=context),
                skills=skills,
                permissions=self.get_permissions(),
                response_format=self.get_response_format(),
                system_prompt=self.get_system_prompt().content
                )
        else:
            session = self.create_session(context=context)
            prompt = self.get_prompt()
            return CompiledSubAgent(name=prompt.name, description=prompt.description, runnable=RunnablePassthrough.assign(rubric=get_rubic, todos=get_todos) | session)

    async def aread_todos(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> list[Todo]:
            return self.read_todos(runtime=runtime)

    def read_todos(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> list[Todo]:
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan:
            return plan.todos
        return []

    async def aread_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> str:
        return self.read_rubric(runtime=runtime)

    def read_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]]) -> str:
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan:
            return plan.rubric
        return ""

    async def awrite_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]], rubric: str):
            return self.write_rubric(runtime=runtime, rubric=rubric)

    def write_rubric(self, runtime: ToolRuntime[Any, AgentState[Any]], rubric: str):
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan is None:
            plan = EPFPlan()
        plan.rubric = rubric
        runtime.config["configurable"][PLAN_CONFIG] = plan

class EPFSupervisorAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, agents: List[EPFBaseAgent], tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, skills=skills, provider=provider)
        self._memory: list[str] = [AGENT_MEMORY_FILE]
        self._skills_dirs: list[str] = [AGENT_SKILLS_DIR]
        self._agents: List[EPFBaseAgent] = []
        for agent in agents:
            self._agents.append(agent)

    def create_sub_agents(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None:
        sub_agents: list[SubAgent | CompiledSubAgent | AsyncSubAgent] = []
        for agent in self._agents:
            subagent: SubAgent | CompiledSubAgent | AsyncSubAgent = agent.create_sub_agent_session(context=context, backend=backend)
            sub_agents.append(subagent)
        return sub_agents

class EPFSubAgent:

    model: BaseChatModel
    system_prompt: str | None = None
    tools: Sequence[BaseTool] | None = None
    middleware: Sequence[AgentMiddleware[Any, Any, Any]] | None = None
    context_schema: type[Any] | None = None
    state_schema: type[AgentState[Any]] | None = None
    prepare_messages: Callable[[list[AnyMessage]], list[AnyMessage]] | None = None

    def __init__(self, model: BaseChatModel):
        self.model = model