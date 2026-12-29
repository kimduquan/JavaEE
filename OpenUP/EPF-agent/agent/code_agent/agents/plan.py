from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt

from epf_agent.epf_agent import EPFAgent
from provider import EPFAgentProvider


class EPFCodePlanAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], mcp_tools: list[BaseTool], provider: EPFAgentProvider):
        super().__init__(sub_agent_type="SubAgent", prompt=prompt, prompt_result=prompt_result, tools=tools, mcp_tools=mcp_tools, provider=provider)