from fastmcp import Skill
from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt
from langchain.agents.middleware import InterruptOnConfig
from langchain.agents.middleware.todo import WriteTodosInput

from epf_agent.epf_agent import EPFAgent
from middleware import EPFTodoListMiddleware
from provider import EPFAgentProvider
from session import EPFAgentSessionContext


class EPFPlanAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("CompiledSubAgent", prompt, prompt_result, tools, skills, provider)
        self._middleware.append(EPFTodoListMiddleware())
        self._tools.append(self._write_rubric_tool)

    def get_interrupt_on(self, context: EPFAgentSessionContext) -> dict[str, bool | InterruptOnConfig]:
        interrupt_on = super().get_interrupt_on(context=context)
        interrupt_on["write_todos"] = InterruptOnConfig(allowed_decisions=["approve","reject","edit","respond"],args_schema=WriteTodosInput)
        interrupt_on["write_rubric"] = InterruptOnConfig(allowed_decisions=["approve","reject","edit","respond"],args_schema=WriteTodosInput)
        return interrupt_on