from acp.schema import (
    ClientCapabilities,
    Implementation,
)

class EPFAgentClient:
    protocol_version: int
    client_capabilities: ClientCapabilities | None = None
    client_info: Implementation | None = None

    def __init__(self, protocol_version: int, client_capabilities: ClientCapabilities | None, client_info: Implementation | None):
        self.protocol_version = protocol_version
        self.client_capabilities = client_capabilities
        self.client_info = client_info