import asyncio
import litellm

from acp import run_agent
from deepagents import create_deep_agent
from langgraph.checkpoint.memory import MemorySaver
from deepagents_acp.server import AgentServerACP

async def main() -> None:
    # Initialize litellm client for the desired model
    agent = create_deep_agent(
        model="litellm:ollama/north-mini-code-1.0",
        system_prompt="You are a helpful coding assistant",
        checkpointer=MemorySaver(),
    )
    
    server = AgentServerACP(agent)
    await run_agent(server)

if __name__ == "__main__":
    asyncio.run(main())