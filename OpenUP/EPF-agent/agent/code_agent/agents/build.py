from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt

from code_agent.code_agent import EPFCodeAgent
from provider import EPFAgentProvider


class EPFCodeBuildAgent(EPFCodeAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="CompiledSubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, mcp_tools=mcp_tools, provider=provider)