from fastmcp.skills.skill import Skill
from langchain.mcp.adapter import MCPAdapter
from langchain.mcp.tools import as_langchain_tool
from langchain_core.tools.base import BaseTool
from fastmcp.skills.models import MCPSkill

from constant import SKILLS_EXTENSION


async def list_tools(mcp: MCPAdapter) -> list[BaseTool]:
    tools = await mcp.client.list_tools()
    langchain_tools: list[BaseTool] = []
    for tool in tools:
        langchain_tool: BaseTool = await as_langchain_tool(tool=tool, client=mcp.client)
        langchain_tools.append(langchain_tool)
    return langchain_tools

def has_extension(mcp: MCPAdapter, extension: str) -> bool:
    extensions = mcp.client.server_capabilities.extensions
    if extensions and extension in extensions:
        return True
    return False

async def read_skills(mcp: MCPAdapter) -> list[Skill]:
    skills: list[Skill] = []
    if has_extension(mcp=mcp, extension=SKILLS_EXTENSION):
        mcp_skills: list[MCPSkill] = await mcp.client.list_skills()
        for mcp_skill in mcp_skills:
            skill: Skill = mcp.client.read_skill(mcp_skill.uri)
            skills.append(skill)
    return skills