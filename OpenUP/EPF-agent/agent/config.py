import os
from acp.schema import Implementation

DEBUG = os.environ.get("DEBUG", "true").lower() == "true"
LLM_NAME = os.environ.get("LLM_NAME", "gemma4-e4b-it-qat")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "openai")
LLM = LLM_PROVIDER + "/" + LLM_NAME
LLM_API_URL = os.environ.get("LLM_API_URL", "http://llm-192-168-1-220.nip.io/openai/v1")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "EMPTY")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = os.environ.get("PORT", "8123")
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:9197/agent/mcp")
SEARCH_ENABLE = os.environ.get("SEARCH_ENABLE", "false").lower() == "true"
SEARCH_MCP_SERVER_URL = os.environ.get("SEARCH_MCP_SERVER_URL", "http://mcp-searxng-192-168-1-242.nip.io/mcp")
REDIS_ENABLE = os.environ.get("REDIS_ENABLE", "false").lower() == "true"
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
REDIS_DATABASE = os.environ.get("REDIS_DATABASE", "0")
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", "")
REDIS_CONNECTION_STRING = "redis://:" + REDIS_PASSWORD + "@" + REDIS_HOST + ":" + REDIS_PORT + "/" + REDIS_DATABASE
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "20"))
LLM_BACKOFF_FACTOR = float(os.environ.get("LLM_BACKOFF_FACTOR", "2"))
LLM_INITIAL_DELAY = float(os.environ.get("LLM_INITIAL_DELAY", "1"))
LLM_MAX_DELAY = float(os.environ.get("LLM_MAX_DELAY", "60"))
AGENT_NAME = os.environ.get("AGENT_NAME", "EPF-agent")
AGENT_TITLE = os.environ.get("AGENT_TITLE", "EPF Agent")
AGENT_VERSION = os.environ.get("AGENT_VERSION", "1.0.0")
AGENT_INFO: Implementation = Implementation(
    name=AGENT_NAME,
    title=AGENT_TITLE,
    version=AGENT_VERSION
)