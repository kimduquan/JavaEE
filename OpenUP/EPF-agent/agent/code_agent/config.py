import os
from acp.schema import Implementation


CODE_MCP_SERVER_URL = os.environ.get("CODE_MCP_SERVER_URL", "http://localhost:9197/agent/code/mcp")
CODE_AGENT_NAME = os.environ.get("CODE_AGENT_NAME", "EPF-code-agent")
CODE_AGENT_TITLE = os.environ.get("CODE_AGENT_TITLE", "EPF Code Agent")
CODE_AGENT_VERSION = os.environ.get("CODE_AGENT_VERSION", "1.0.0")
CODE_AGENT_INFO: Implementation = Implementation(
    name=CODE_AGENT_NAME,
    title=CODE_AGENT_TITLE,
    version=CODE_AGENT_VERSION
)