from dataclasses import dataclass
from deepagents.graph import DeepAgentState
from deepagents.backends.protocol import FileOperationError
from langchain.chat_models import BaseChatModel
from pydantic import BaseModel
from langchain.agents.middleware.todo import Todo


@dataclass
class FileDownloadResult:
    content: str | None = None
    error: FileOperationError | str | None = None

@dataclass
class FetchUrlResult:
    content: str | None = None
    error: str | None = None

class EPFPlan(BaseModel):
    todos: list[Todo] | None = None
    rubric: str | None = None

class WriteRubricInput(BaseModel):
    """Input schema for the `write_rubric` tool."""

    rubric: str


class EPFModel:
    def __init__(self, name: str, value: str, model: BaseChatModel, description: str | None = None):
        self.name: str = name
        self.value: str = value
        self.description: str | None = description
        self.model: BaseChatModel = model

    def as_dict(self) -> dict[str, str]:
        data: dict[str, str] = {}
        data["name"] = self.name
        data["value"] = self.value
        data["description"] = self.description
        return data

class EPFAgentState(DeepAgentState):
    """"""

class EPFAgentContext:
    """"""

@dataclass
class EPFAgentResponse:
    """"""