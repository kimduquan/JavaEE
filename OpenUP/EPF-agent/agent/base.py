from typing import Any, Literal
from deepagents import AsyncSubAgent, CompiledSubAgent, SubAgent
from langchain.chat_models import BaseChatModel
from langchain.messages import SystemMessage
from langchain_core.tools.base import BaseTool
from langchain_litellm import ChatLiteLLM
from langgraph.pregel import Pregel
from langgraph.graph.state import CompiledStateGraph
from mcp_types import GetPromptResult, Prompt
from acp.schema import (
    SessionMode,
)

from backend import EPFAgentBackend
from config import LLM, LLM_API_KEY, LLM_API_URL, LLM_NAME
from model import EPFModel
from provider import EPFAgentProvider
from session import EPFAgentSessionContext


MODELS: list[EPFModel] = [
    EPFModel(name=LLM_NAME, value=LLM, description=LLM_NAME, model=ChatLiteLLM(model=LLM, api_base=LLM_API_URL, api_key=LLM_API_KEY))
]

def get_agent_models() -> list[dict[str, str]]:
    agent_models: list[dict[str, str]] = []
    for model in MODELS:
        agent_models.append(model.as_dict())
    return agent_models

SubAgentType = Literal["SubAgent"] | Literal["CompiledSubAgent"]

class EPFBaseAgent:
    def __init__(self, sub_agent_type: SubAgentType, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], provider: EPFAgentProvider):
        self._name: str = prompt.title
        self._sub_agent_type: SubAgentType = sub_agent_type
        self._prompt: Prompt = prompt
        self._mode: SessionMode = SessionMode(id=prompt.name, name=prompt.title, description=prompt.description)
        self._system_prompt: SystemMessage = SystemMessage(content=prompt_result.messages[-1].content.text)
        self._tools: list[BaseTool] = []
        for tool in tools:
            self._tools.append(tool)
        self._provider: EPFAgentProvider = provider

    def get_model(self, model: str) -> BaseChatModel:
        for agent_model in MODELS:
            if agent_model.value == model:
                return agent_model.model

    def get_system_prompt(self) -> SystemMessage:
        return self._system_prompt

    def get_prompt(self) -> Prompt:
            return self._prompt

    def get_mode(self) -> SessionMode:
        return self._mode

    def get_provider(self) -> EPFAgentProvider:
        return self._provider

    def get_tools(self) -> list[BaseTool]:
        return self._tools

    def create_sub_agents(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> list[SubAgent | CompiledSubAgent | AsyncSubAgent] | None:
        return None

    def create_session(self, context: EPFAgentSessionContext) -> CompiledStateGraph:
        return None

    def create_sub_agent_session(self, context: EPFAgentSessionContext, backend: EPFAgentBackend) -> SubAgent | CompiledSubAgent | AsyncSubAgent:
        return None

    def create_code_session(self, context: EPFAgentSessionContext) -> Pregel[Any, Any, Any, Any]:
        return None