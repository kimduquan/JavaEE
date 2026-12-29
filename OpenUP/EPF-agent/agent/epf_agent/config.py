import os
from acp.schema import Implementation


MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:9197/agent/mcp")
AGENT_NAME = os.environ.get("AGENT_NAME", "EPF-agent")
AGENT_TITLE = os.environ.get("AGENT_TITLE", "EPF Agent")
AGENT_VERSION = os.environ.get("AGENT_VERSION", "1.0.0")
AGENT_INFO: Implementation = Implementation(
    name=AGENT_NAME,
    title=AGENT_TITLE,
    version=AGENT_VERSION
)