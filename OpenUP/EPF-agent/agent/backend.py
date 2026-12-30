import json
from typing import Any
from urllib.parse import SplitResult, urlencode
from deepagents.backends.state import StateBackend
from deepagents.backends.protocol import DeleteResult, EditResult, ExecuteResponse, FileDownloadResponse, FileUploadResponse, GlobResult, GrepResult, LsResult, ReadResult, SandboxBackendProtocol, WriteResult
from pydantic.type_adapter import TypeAdapter

from model import FetchUrlResult, FileDownloadResult
from session import EPFAgentSessionContext, get_session_id


class EPFAgentBackend(StateBackend):

    def __init__(self, context: EPFAgentSessionContext):
        super().__init__()
        self._context = context
        self._client = context.client
        self._connection = context.connection

    async def _call_fs_ext_read_method(self, session_id: str, method: str, path: str, params: dict[str, Any]) -> str :
        cwd = self._context.session_context.cwd
        query = urlencode(params)
        if path.startswith("/"):
            path = cwd + path
        else:
            path = cwd + "/" + path
        url = SplitResult(scheme=method, netloc=cwd, path=path, query=query, fragment="").geturl()
        response = await self._connection.read_text_file(session_id=session_id, path=url)
        return response.content

    async def _call_fs_ext_write_method(self, session_id: str, method: str, path: str, params: dict[str, Any], data: str):
        cwd = self._context.session_context.cwd
        query = urlencode(params)
        if path.startswith("/"):
            path = cwd + path
        else:
            path = cwd + "/" + path
        url= SplitResult(scheme=method, netloc=cwd, path=path, query=query, fragment="").geturl()
        await self._connection.write_text_file(session_id=session_id, path=url, content=data)

    async def _download_file(self, session_id: str, path: str) -> FileDownloadResponse:
        try:
            result = await self._call_fs_ext_read_method(
                session_id=session_id,
                method="download",
                path=path,
                params={}
            )
            downloadResult = TypeAdapter(FileDownloadResult).validate_json(result)
            content: bytes | None = None
            if downloadResult.content is not None:
                content = downloadResult.content.encode(errors="ignore")
            return FileDownloadResponse(path=path, content=content, error=downloadResult.error)
        except Exception as ex:
            return FileDownloadResponse(path=path, error=ex)

    async def _upload_file(self, session_id: str, file: tuple[str, bytes]) -> FileUploadResponse:
        try:
            path, content = file
            await self._call_fs_ext_write_method(
                session_id=session_id,
                method="upload",
                path=path,
                params={},
                data=content.decode(errors="ignore"))
            return FileUploadResponse(path=path)
        except Exception as ex:
            return FileUploadResponse(path=path, error=ex)

    async def als(self, path: str) -> LsResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="ls",
                    path=path,
                    params={}
                )
                return TypeAdapter(LsResult).validate_json(result)
            except Exception as ex:
                return LsResult(error=ex)
        else:
            return await super().als(path=path)

    async def aread(
            self,
            file_path: str,
            offset: int = 0,
            limit: int = 2000,
        ) -> ReadResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="read",
                    path=file_path,
                    params={"offset": offset, "limit": limit}
                    )
                return TypeAdapter(ReadResult).validate_json(result)
            except Exception as ex:
                return ReadResult(error=ex)
        else:
            return await super().aread(file_path=file_path, offset=offset, limit=limit)

    async def agrep(
            self,
            pattern: str,
            path: str | None = None,
            glob: str | None = None,
            *,
            max_count: int | None = None,
            ignore_case: bool = False,
        ) -> GrepResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                params: dict[str, Any] = {"pattern": pattern}
                if path is not None:
                    params["path"] = path
                if glob is not None:
                    params["glob"] = glob
                if max_count is not None:
                    params["max_count"] = max_count
                params["ignore_case"] = ignore_case
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="grep",
                    path="/",
                    params=params
                    )
                return TypeAdapter(GrepResult).validate_json(result)
            except Exception as ex:
                return GrepResult(error=ex)
        else:
            return await super().agrep(pattern=pattern, path=path, glob=glob, max_count=max_count)

    async def aglob(self, pattern: str, path: str | None = None) -> GlobResult:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                params: dict[str, Any] = {"pattern": pattern}
                if path is not None:
                    params["path"] = path
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="glob",
                    path="/",
                    params={"pattern": pattern}
                )
                return TypeAdapter(GlobResult).validate_json(result)
            except Exception as ex:
                return GlobResult(error=ex)
        else:
            return await super().aglob(pattern=pattern, path=path)

    async def awrite(
            self,
            file_path: str,
            content: str,
        ) -> WriteResult:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            try:
                await self._call_fs_ext_write_method(
                    session_id=session_id,
                    method="write",
                    path=file_path,
                    params={},
                    data=content
                    )
                return WriteResult(path=file_path)
            except Exception as ex:
                return WriteResult(error=ex)
        else:
            return await super().awrite(file_path=file_path, content=content)

    async def aedit(
            self,
            file_path: str,
            old_string: str,
            new_string: str,
            replace_all: bool = False,  # noqa: FBT001, FBT002
        ) -> EditResult:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            try:
                await self._call_fs_ext_write_method(
                    session_id=session_id,
                    method="edit",
                    path=file_path,
                    params={"replace_all": replace_all},
                    data=json.dumps({"old_string": old_string, "new_string": new_string})
                )
                return EditResult(path=file_path)
            except Exception as ex:
                return EditResult(error=ex)
        else:
            return await super().aedit(file_path=file_path, old_string=old_string, new_string=new_string, replace_all=replace_all)

    async def adelete(self, file_path: str) -> DeleteResult:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            try:
                await self._call_fs_ext_write_method(
                    session_id=session_id,
                    method="delete",
                    path=file_path,
                    params={},
                    data=""
                )
                return DeleteResult(path=file_path)
            except Exception as ex:
                return DeleteResult(error=ex)
        else:
            return await super().adelete(file_path=file_path)

    async def adownload_files(self, paths: list[str]) -> list[FileDownloadResponse]:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            responses: list[FileDownloadResponse] = []
            for path in paths:
                response = await self._download_file(session_id=session_id, path=path)
                responses.append(response)
            return responses
        else:
            return await super().adownload_files(paths=paths)

    async def aupload_files(self, files: list[tuple[str, bytes]]) -> list[FileUploadResponse]:
        if self._client.client_capabilities.fs.write_text_file is True:
            session_id = get_session_id()
            responses: list[FileUploadResponse] = []
            for file in files:
                response = await self._upload_file(session_id=session_id, file=file)
                responses.append(response)
            return responses
        else:
            return await super().aupload_files(files=files)

    async def afetch_url(self, url: str) -> FetchUrlResult:
        """Fetch content of a url. Return markdown text"""
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            try:
                result = await self._call_fs_ext_read_method(
                    session_id=session_id,
                    method="fetch",
                    path="",
                    params={"url": url}
                    )
                return TypeAdapter(FetchUrlResult).validate_json(result)
            except Exception as ex:
                return FetchUrlResult(error=ex)
        else:
            return FetchUrlResult()


class EPFAgentSandboxBackend(EPFAgentBackend, SandboxBackendProtocol):

    def __init__(self, context: EPFAgentSessionContext):
        super().__init__(context=context)

    async def aexecute(
            self,
            command: str,
            *,
            timeout: int | None = None,
        ) -> ExecuteResponse:
        if self._client.client_capabilities.fs.read_text_file is True:
            session_id = get_session_id()
            params: dict[str, Any] = {"command": command}
            if timeout is not None:
                params["timeout"] = timeout
            result = await self._call_fs_ext_read_method(
                session_id=session_id,
                method="execute",
                path="",
                params=params
                )
            return TypeAdapter(ExecuteResponse).validate_json(result)
        return ExecuteResponse(output="")