import asyncio
from http import HTTPStatus
import json
from typing import Any, Callable, Sequence
from urllib.parse import urlsplit
from acp import Agent
from acp.agent.connection import AgentSideConnection
from acpremote.auth import is_bearer_authorized
from acpremote import ServerMetadata, build_server_metadata, open_websocket_stream_bridge
from websockets import ServerConnection, Subprotocol, serve
from websockets.datastructures import Headers
from websockets.http11 import Request, Response
from acpremote.config import ServerOptions, TransportOptions

_ACP_SUBPROTOCOL = Subprotocol("acp.v1")


def _select_acp_subprotocol(
    connection: ServerConnection,
    subprotocols: Sequence[Subprotocol],
) -> Subprotocol | None:
    del connection
    return _ACP_SUBPROTOCOL if _ACP_SUBPROTOCOL in subprotocols else None

async def run_agent(
    to_agent:  Callable[[AgentSideConnection], Agent] | Agent,
    input_stream: Any = None,
    output_stream: Any = None,
    *,
    use_unstable_protocol: bool = False,
    **connection_kwargs: Any,
) -> None:
    conn = AgentSideConnection(
        to_agent,
        input_stream,
        output_stream,
        listening=False,
        use_unstable_protocol=use_unstable_protocol,
        **connection_kwargs,
    )
    try:
        await conn.listen()
    finally:
        await asyncio.shield(conn.close())

async def run_remote_agent_connection(
    to_agent:  Callable[[AgentSideConnection], Agent] | Agent,
    websocket: ServerConnection,
    *,
    options: TransportOptions | None = None,
) -> None:
    resolved_options = options or TransportOptions()
    bridge = await open_websocket_stream_bridge(
        websocket,
        reader_limit=resolved_options.reader_limit,
    )
    try:
        await run_agent(
            to_agent,
            input_stream=bridge.writer,
            output_stream=bridge.reader,
            use_unstable_protocol=resolved_options.use_unstable_protocol,
        )
    finally:
        await bridge.close()

async def serve_remote_agent(
    to_agent:  Callable[[AgentSideConnection], Agent] | Agent,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
    options: TransportOptions | None = None,
    server_options: ServerOptions | None = None,
) -> asyncio.Server:
    if options is not None and server_options is not None:
        raise ValueError("pass either options or server_options, not both")
    resolved_server_options = server_options or ServerOptions(
        transport=options or TransportOptions(),
    )
    resolved_transport = resolved_server_options.transport
    metadata = build_server_metadata(resolved_server_options)

    return await serve(
        lambda websocket: run_remote_agent_connection(
            to_agent,
            websocket,
            options=resolved_transport,
        ),
        host,
        port,
        process_request=lambda connection, request: _process_request(
            connection,
            request,
            server_options=resolved_server_options,
            metadata=metadata,
        ),
        compression=resolved_transport.compression,
        open_timeout=resolved_transport.open_timeout,
        ping_interval=resolved_transport.ping_interval,
        ping_timeout=resolved_transport.ping_timeout,
        close_timeout=resolved_transport.close_timeout,
        max_size=resolved_transport.max_size,
        max_queue=resolved_transport.max_queue,
        subprotocols=[_ACP_SUBPROTOCOL],
        select_subprotocol=_select_acp_subprotocol,
    )


async def serve_acp(
    to_agent:  Callable[[AgentSideConnection], Agent] | Agent,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
    mount_path: str = "/acp",
    bearer_token: str | None = None,
    options: TransportOptions | None = None,
    supported_agent_families: tuple[str, ...] = (),
    remote_cwd: str | None = None,
) -> asyncio.Server:
    return await serve_remote_agent(
        to_agent=to_agent,
        host=host,
        port=port,
        server_options=ServerOptions(
            mount_path=mount_path,
            bearer_token=bearer_token,
            supported_agent_families=supported_agent_families,
            remote_cwd=remote_cwd,
            transport=options or TransportOptions(),
        ),
    )

def _request_path(request: Request) -> str:
    parsed = urlsplit(request.path)
    return parsed.path or "/"


def _process_request(
    connection: ServerConnection,
    request: Request,
    *,
    server_options: ServerOptions,
    metadata: ServerMetadata,
) -> Response | None:
    del connection
    request_path = _request_path(request)

    if request_path == metadata.health_path:
        return _text_response(HTTPStatus.OK, "ok\n")
    if request_path == metadata.metadata_path:
        body = json.dumps(metadata.to_json_dict(), sort_keys=True).encode("utf-8")
        return _response(
            HTTPStatus.OK,
            body=body,
            content_type="application/json",
        )
    if request_path == metadata.websocket_path:
        if is_bearer_authorized(request.headers, server_options.bearer_token):
            return None
        return _response(
            HTTPStatus.UNAUTHORIZED,
            body=b"missing or invalid bearer token\n",
            content_type="text/plain; charset=utf-8",
            extra_headers=(("WWW-Authenticate", 'Bearer realm="acpremote"'),),
        )
    return _text_response(HTTPStatus.NOT_FOUND, "not found\n")


def _text_response(status: HTTPStatus, body: str) -> Response:
    return _response(
        status,
        body=body.encode("utf-8"),
        content_type="text/plain; charset=utf-8",
    )


def _response(
    status: HTTPStatus,
    *,
    body: bytes,
    content_type: str,
    extra_headers: tuple[tuple[str, str], ...] = (),
) -> Response:
    headers = Headers()
    headers["Content-Type"] = content_type
    headers["Content-Length"] = str(len(body))
    for header_name, header_value in extra_headers:
        headers[header_name] = header_value
    return Response(
        status_code=int(status),
        reason_phrase=status.phrase,
        headers=headers,
        body=body,
    )