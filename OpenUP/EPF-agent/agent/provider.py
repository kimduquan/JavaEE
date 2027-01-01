from langchain.mcp.adapter import MCPAdapter
from langchain_core.tools.base import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.store.base import BaseStore
from langgraph.cache.base import BaseCache
from langgraph.checkpoint.redis import AsyncRedisSaver
from langgraph.store.redis import AsyncRedisStore
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.cache.memory import InMemoryCache
from redisvl.redis.connection import RedisConnectionFactory
from langgraph.cache.redis import RedisCache

from util import list_tools


class EPFAgentProvider:

    def __init__(self, checkpointer: BaseCheckpointSaver, store: BaseStore, cache: BaseCache, search_tools: list[BaseTool]):
        self._checkpointer: BaseCheckpointSaver = checkpointer
        self._store: BaseStore = store
        self._cache: BaseCache = cache
        self._search_tools: list[BaseTool] = search_tools

    def get_checkpointer(self) -> BaseCheckpointSaver:
        return self._checkpointer

    def get_store(self) -> BaseStore:
        return self._store

    def get_cache(self) -> BaseCache:
        return self._cache

    def get_search_tools(self) -> list[BaseTool]:
        return self._search_tools

async def create_agent_provider(redis_saver: AsyncRedisSaver, redis_store: AsyncRedisStore, connection_string: str, search_mcp: MCPAdapter) -> EPFAgentProvider:
    await redis_saver.setup()
    await redis_store.setup()
    search_tools: list[BaseTool] = await list_tools(mcp=search_mcp)
    redis = RedisConnectionFactory.get_async_redis_connection(connection_string)
    redis_cache = RedisCache(redis=redis)
    return EPFAgentProvider(checkpointer=redis_saver, store=redis_store, cache=redis_cache, search_tools=search_tools)

async def create_local_agent_provider(search_mcp: MCPAdapter) -> EPFAgentProvider:
    search_tools: list[BaseTool] = await list_tools(mcp=search_mcp)
    return EPFAgentProvider(checkpointer=InMemorySaver(), store=InMemoryStore(), cache=InMemoryCache(), search_tools=search_tools)