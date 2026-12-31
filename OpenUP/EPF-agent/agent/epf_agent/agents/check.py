from typing import Any, Callable, Mapping
from deepagents.middleware import RubricEvaluation, RubricState
from fastmcp import Skill
from langchain.chat_models import BaseChatModel
from langchain.messages import AnyMessage
from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt

from backend import EPFAgentBackend, EPFAgentSandboxBackend
from epf_agent.epf_agent import EPFAgent, EPFSubAgent
from provider import EPFAgentProvider
from session import EPFAgentSessionContext


class EPFCheckGrader(EPFSubAgent):
    prepare_messages: Callable[[list[AnyMessage]], list[AnyMessage]] | None = None
    build_state: Callable[[RubricState, int], Mapping[str, Any]] | None = None
    max_iterations: int = 3
    on_evaluation: Callable[[RubricEvaluation], None] | None = None

    def __init__(self, model: BaseChatModel):
        super().__init__(model)

class EPFCheckAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("SubAgent", prompt, prompt_result, tools, skills, provider)
        self._tools.append(self._read_todos_tool)
        self._tools.append(self._read_rubric_tool)

    def get_grader(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> EPFCheckGrader:
        model = self.get_model(context.session_context.model)
        grader: EPFCheckGrader = EPFCheckGrader(model=model)
        grader.tools = [self._read_todos_tool]
        return grader

    def get_permissions(self) -> list[FilesystemPermission]:
        return []

    def get_default_backend(self, context: EPFAgentSessionContext) -> EPFAgentBackend:
        return EPFAgentSandboxBackend(context=context)