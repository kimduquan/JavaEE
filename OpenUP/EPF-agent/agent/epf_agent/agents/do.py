from typing import Any
from deepagents import RubricMiddleware
from fastmcp import Skill
from langchain.agents import AgentState
from langchain.tools import BaseTool
from langchain_quickjs import CodeInterpreterMiddleware
from mcp_types import GetPromptResult, Prompt
from langchain.agents.middleware.types import (
    AgentMiddleware,
    AgentState
)

from backend import EPFAgentBackend, EPFAgentSandboxBackend
from epf_agent.agents.check import EPFCheckAgent
from epf_agent.epf_agent import EPFAgent
from provider import EPFAgentProvider
from session import EPFAgentSessionContext


class EPFDoAgent(EPFAgent):
    def __init__(self, check_agent: EPFCheckAgent, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("CompiledSubAgent", prompt, prompt_result, tools, skills, provider)
        self._check_agent: EPFCheckAgent = check_agent
        self._middleware.append(CodeInterpreterMiddleware())
        self._tools.append(self._read_todos_tool)

    def get_middleware(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[AgentMiddleware[AgentState[Any], None, Any]]:
        middleware: list[AgentMiddleware[AgentState[Any], None, Any]] = []
        middleware.extend(self._middleware)
        grader = self._check_agent.get_grader(context=context, backend=backend)
        middleware.append(
            RubricMiddleware(
                model=grader.model,
                system_prompt=grader.system_prompt,
                tools=grader.tools,
                grader_middleware=grader.middleware,
                grader_context_schema=grader.context_schema,
                grader_state_schema=grader.state_schema,
                prepare_messages_for_grader=grader.prepare_messages,
                build_grader_state=grader.build_state,
                max_iterations=grader.max_iterations,
                on_evaluation=grader.on_evaluation
                )
            )
        return middleware

    def get_default_backend(self, context: EPFAgentSessionContext) -> EPFAgentBackend:
        return EPFAgentSandboxBackend(context=context)
    
    def get_permissions(self) -> list[FilesystemPermission]:
        return []