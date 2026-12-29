from fastmcp import Skill
from langchain.tools import BaseTool
from mcp_types import GetPromptResult, Prompt

from epf_agent.epf_agent import EPFAgent
from provider import EPFAgentProvider


class EPFActionAgent(EPFAgent):
    def __init__(self, prompt: Prompt, prompt_result: GetPromptResult, tools: list[BaseTool], skills: list[Skill], provider: EPFAgentProvider):
        super().__init__("SubAgent", prompt, prompt_result, tools, skills, provider)