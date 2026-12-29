from typing import Any
from langchain.agents.middleware import TodoListMiddleware
from langchain.messages import ToolMessage
from langchain_core.tools import StructuredTool
from langchain.agents.middleware.todo import PlanningState, Todo, WriteTodosInput
from langgraph.prebuilt import ToolRuntime
from langgraph.graph.state import Command

from epf_agent.constant import PLAN_CONFIG
from model import EPFPlan


class EPFTodoListMiddleware(TodoListMiddleware):
    def __init__(self):
        super().__init__()
        self.tools = [
            StructuredTool.from_function(
                name="write_todos",
                description=self.tool_description,
                func=self.write_todos,
                coroutine=self.awrite_todos,
                args_schema=WriteTodosInput,
                infer_schema=False,
                )
        ]

    async def awrite_todos(self, runtime: ToolRuntime[Any, PlanningState[Any]], todos: list[Todo]) -> Command[Any]:
        return self.write_todos(runtime=runtime, todos=todos)

    def write_todos(self, runtime: ToolRuntime[Any, PlanningState[Any]], todos: list[Todo]) -> Command[Any]:
        plan: EPFPlan | None = runtime.config["configurable"].get(PLAN_CONFIG)
        if plan is None:
            plan = EPFPlan()
        plan.todos = []
        for todo in todos:
            plan.todos.append(todo)
        runtime.config["configurable"][PLAN_CONFIG] = plan
        return Command(
            update={
                "todos": todos,
                "messages": [
                    ToolMessage(f"Updated todo list to {todos}", tool_call_id=runtime.tool_call_id)
                ],
            }
        )