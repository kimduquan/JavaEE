import type {
FileSystem,
FileTreeNode,
HostRequestContext,
} from '@acp-components/react';
import { get, set, entries, createStore } from 'idb-keyval';
import picomatch from 'picomatch';

const DB_NAME = "acp-filesystem";
const handleStore = createStore(DB_NAME, "workspace-directory-handles")

async function getHandle(name: string): Promise<FileSystemDirectoryHandle | null> {
    const handle = await get(name, handleStore);
    if(handle){
        return handle;
    }
    return null;
}

async function getHandles(): Promise<[string, FileSystemDirectoryHandle][]> {
    return entries(handleStore);
}

async function setHandle(name: string, handle: FileSystemDirectoryHandle): Promise<void> {
    return await set(name, handle, handleStore);
}

function parseSegments(path: string): string[] {
    const raw: string[] = path.trim().split('/');
    let left = 0;
    for(; left < raw.length; left++){
        if(raw[left].length > 0){
            break;
        }
    }
    let right = raw.length - 1;
    for(; right >= left; right--){
        if(raw[right].length > 0){
            break;
        }
    }
    return raw.slice(left, right + 1);
}

async function getWorkspace(segments: string[]): Promise<Workspace | null> {
    const workspaceName = segments[0];
    const handle = await getHandle(workspaceName);
    if(handle){
        return { name: workspaceName, handle: handle };
    }
    return null;
}

interface Workspace {
    handle: FileSystemDirectoryHandle,
    name: string
}

interface DirectoryEntry {
    name: string,
    handle: FileSystemDirectoryHandle | FileSystemFileHandle,
    directory: FileSystemDirectoryHandle,
}

async function intakDirectoryEntry(directoryHandle: FileSystemDirectoryHandle, relativePath: string[]): Promise<DirectoryEntry | null> {
    let parentHandle = directoryHandle;
    let latestDirectoryEntry: DirectoryEntry | null = null;
    for(let i = 0; i < relativePath.length; i++){
        const pathSegment = relativePath[i];
        console.log("relative path:", pathSegment);
        let directoryEntry: DirectoryEntry | null = null;
        for await(const [name, entryHandle] of parentHandle.entries()){
            if(name == pathSegment){
                directoryEntry = {name: name, handle:entryHandle, directory:parentHandle};
                break;
            }
        }
        if(directoryEntry){
            latestDirectoryEntry = directoryEntry;
            switch(directoryEntry.handle.kind){
                case 'directory':
                    parentHandle = directoryEntry.handle;
                    break;
                case 'file':
                    if(i < relativePath.length - 1){
                        return null;
                    }
                    break;
            }
        }
        else{
            return null;
        }
    }
    return latestDirectoryEntry;
}

async function getDirectoryEntries(workspaceHandle: FileSystemDirectoryHandle, directoryHandle: FileSystemDirectoryHandle): Promise<DirectoryEntry[] | null> {
    const relativePath = await workspaceHandle.resolve(directoryHandle);
    if(relativePath){
        const entries: DirectoryEntry[] = [];
        for await(const [name, handle] of directoryHandle.entries()){
            const directoryEntry: DirectoryEntry = {
                name: name,
                handle: handle,
                directory: directoryHandle
            };
            entries.push(directoryEntry);
        }
        return entries;
    }
    return null;
}

async function getEntryPath(workspace: Workspace, directoryHandle: FileSystemHandle): Promise<string[] | null> {
    return await workspace.handle.resolve(directoryHandle);
}

async function getFileInfo(directoryPath: string[], directoryEntry: DirectoryEntry): Promise<FileInfo> {
    let size: number | undefined = undefined;
    let modified_at: string | undefined = undefined;
    if(directoryEntry.handle.kind == "file"){
        const fileHandle: FileSystemFileHandle = directoryEntry.handle;
        const file = await fileHandle.getFile();
        size = file.size;
        modified_at = "" + file.lastModified;
    }
    return {
        path: directoryPath.concat(directoryEntry.name).join("/"),
        is_dir: directoryEntry.handle.kind == "directory",
        size: size,
        modified_at: modified_at
    };
}

async function readDirectory(path: string): Promise<FileTreeNode[]> {
    try{
        console.log("[BEGIN]read directory:", path);
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            const relativePath = pathSegments.slice(1);
            let directoryHandle: FileSystemDirectoryHandle | null = null;
            if(relativePath.length > 0){
                const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
                if(directoryEntry && directoryEntry.handle.kind == "directory"){
                    directoryHandle = directoryEntry.handle;
                }
            }
            else{
                directoryHandle = workspace.handle;
            }
            if(directoryHandle){
                const directoryEntries = await getDirectoryEntries(workspace.handle, directoryHandle);
                const directoryPath = await getEntryPath(workspace, directoryHandle);
                if(directoryEntries && directoryPath){
                    const entries: FileTreeNode[] = [];
                    for(const entry of directoryEntries){
                        const entryPath: string[] = [workspace.name].concat(directoryPath).concat(entry.name);
                        entries.push({
                            name: entry.name,
                            kind: entry.handle.kind,
                            path: entryPath.join("/")
                        });
                    }
                    console.log("read directory entries:", path, entries.length);
                    return entries;
                }
            }
        }
        throw new Error("Path '" + path + "' not found.");
    }
    catch(err){
        console.error("read directory error:", path, err);
    }
    finally {
        console.log("[END]read directory:", path);
    }
    return [];
}

function isExtensionMethod(path: string): boolean {
    return path.indexOf("://") != -1;
}

interface FileInfo {
    path: string;
    is_dir?: boolean;
    size?: number;
    modified_at?: string;
}
interface LsResult {
    error?: string;
    entries?: FileInfo[];
}

interface FileData {
    content: string;
    encoding: string;
    created_at?: string;
    modified_at?: string;
}

interface ReadResult {
    error?: string;
    file_data?: FileData;
    total_lines?: number;
    start_line?: number;
    end_line?: number;
    next_offset?: number;
    no_lines_requested?: boolean;
}

interface EditResult {
    error?: string;
    path?: string;
    occurrences?: number;
}

interface GlobResult {
    error?: string;
    matches?: FileInfo[];
    truncated?: boolean;
    truncation_reason?: string;
}

interface ContextLine {
    line: number;
    text: string;
}

interface GrepMatch {
    path: string;
    line: number;
    text: string;
    context_before?: ContextLine[];
    context_after?: ContextLine[];
}

interface GrepResult {
    error?: string;
    matches?: GrepMatch[];
    truncated?: boolean;
}

type FileOperationError = "file_not_found" | "permission_denied" | "is_directory" | "invalid_path" | string;

interface FileDownloadResult {
    content?: string;
    error?: FileOperationError;
}

interface ExecuteResult {
    output: string;
    exit_code?: number;
    truncated?: boolean;
}

function createLineSplitter(): TransformStream<string, string[]> {
    let remainder = '';
    return new TransformStream<string, string[]>({
        transform(chunk, controller) {
            let text = remainder + chunk;
            remainder = '';

            // Hold a trailing \r in case the next chunk starts with \n
            if (text.endsWith('\r')) {
                remainder = '\r';
                text = text.slice(0, -1);
            }

            const lines = text.split(/\r\n|\r|\n/);
            // Keep the incomplete trailing segment for the next chunk
            remainder = (lines.pop() ?? '') + remainder;

            if (lines.length > 0) {
                controller.enqueue(lines);
            }
        },

        flush(controller) {
            if (remainder.length > 0) {
                // Strip trailing standalone \r at EOF (classic Mac line ending)
                const finalLine = remainder.endsWith('\r')
                ? remainder.slice(0, -1)
                : remainder;
                controller.enqueue([finalLine]);
            }
        },
    });
}


async function handleLSMethod(path: string): Promise<LsResult> {
    try{
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            const relativePath = pathSegments.slice(1);
            let directoryHandle: FileSystemDirectoryHandle | null = null;
            if(relativePath.length > 0){
                const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
                if(directoryEntry && directoryEntry.handle.kind == "directory"){
                    directoryHandle = directoryEntry.handle;
                }
            }
            else{
                directoryHandle = workspace.handle;
            }
            if(directoryHandle){
                const directoryEntries = await getDirectoryEntries(workspace.handle, directoryHandle);
                const directoryPath = await getEntryPath(workspace, directoryHandle);
                if(directoryEntries && directoryPath){
                    const result: LsResult = {entries: []};
                    for(const entry of directoryEntries){
                        const fileInfo = await getFileInfo(directoryPath, entry);
                        result.entries?.push(fileInfo);
                    }
                    return result;
                }
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err){
        const result: LsResult = {error: "" + err};
        return result;
    }
}

async function handleReadMethod(path: string, params: Map<string, string>): Promise<ReadResult> {
    try{
        const offsetParam = params.get("offset");
        const offset: number = offsetParam?parseInt(offsetParam):0;
        const limitParam = params.get("limit");
        const limit: number = limitParam?parseInt(limitParam):2000;
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            const relativePath = pathSegments.slice(1);
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry && directoryEntry.handle.kind == "file"){
                const fileHandle: FileSystemFileHandle = directoryEntry.handle;
                const file = await fileHandle.getFile();
                const chunks = file.stream().pipeThrough(new TextDecoderStream()).pipeThrough(createLineSplitter());
                const content: string[] = [];
                let index = 0;
                let countTotalLines = 0;
                let startLine = 0;
                let endLine = 0;
                let next_offset = 0;
                for await(const lines of chunks){
                    for await(const line of lines){
                        let ignored = false;
                        if(index < offset){
                            ignored = true;
                        }
                        if(index >= limit){
                            ignored = true;
                        }
                        if(!ignored){
                            if(content.length == 0){
                                startLine = index + 1;
                            }
                            content.push(line);
                            endLine++;
                            next_offset++;
                        }
                        index++;
                        countTotalLines++;
                    }
                }
                const result: ReadResult = {
                    file_data: {content: content.join('\n'), encoding: "utf-8", modified_at: "" + file.lastModified},
                    total_lines: countTotalLines,
                    start_line: startLine,
                    end_line: endLine,
                    next_offset: next_offset,
                    no_lines_requested: (endLine - startLine) == 0
                };
                return result;
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err){
        const result: ReadResult = {error: "" + err};
        return result;
    }
}

interface EditInput {
    old_string: string;
    new_string: string;
}

async function handleEditMethod(path: string, content: string, params: Map<string, string>): Promise<EditResult> {
    try{
        const imput = JSON.parse(content) as EditInput;
        const replaceAllParam = params.get("replace_all");
        const oldString: string[] = imput.old_string.split("\n");
        const newString: string[] = imput.new_string.split("\n");
        const replaceAll: boolean = replaceAllParam?replaceAllParam.toLowerCase() == "true": false;
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            const relativePath = pathSegments.slice(1);
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry && directoryEntry.handle.kind == "file"){
                const fileHandle: FileSystemFileHandle = directoryEntry.handle;
                const file = await fileHandle.getFile();
                const chunks = file.stream().pipeThrough(new TextDecoderStream()).pipeThrough(createLineSplitter());
                const newConent: string[] = [];
                if(oldString.length != 1){
                    let matchingLineIt = oldString.entries();
                    let matchedLines: string[] = [];
                    let matching: boolean = true;
                    for await(const lines of chunks){
                        for await(const line of lines){
                            if(matching){
                                const matchingLine = matchingLineIt.next();
                                if(matchingLine.value){
                                    if(line == matchingLine.value[1]){
                                        matchedLines.push(line);
                                    }
                                    else{
                                        for(const matchedLine of matchedLines){
                                            newConent.push(matchedLine);
                                        }
                                        newConent.push(line);
                                        matchedLines = [];
                                        matchingLineIt = oldString.entries();
                                    }
                                } // matched all line
                                else{
                                    for(const newLine of newString){
                                        newConent.push(newLine);
                                    }
                                    if(replaceAll){
                                        matchedLines = [];
                                        matchingLineIt = oldString.entries();
                                    }
                                    else{
                                        matching = false;
                                    }
                                }
                            }
                            else{
                                newConent.push(line);
                            }
                        }
                    }
                }
                else{
                    const oldLine = oldString[0];
                    const newLine = newString.join("/");
                    let matching = true;
                    for await(const lines of chunks){
                        for await(const line of lines){
                            if(matching){
                                if(replaceAll){
                                    const tempLine = line.replaceAll(oldLine, newLine);
                                    newConent.push(tempLine);
                                }
                                else{
                                    const tempLine = line.replace(oldLine, newLine);
                                    newConent.push(tempLine);
                                    matching = false;
                                }
                            }
                            else{
                                newConent.push(line);
                            }
                        }
                    }
                }
                const writable = await fileHandle.createWritable();
                await writable.write(newConent.join("\n")).finally(() => writable.close());
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err) {
        const result: EditResult = {error: "" + err};
        return result;
    }
}

async function handleDeleteMethod(path: string): Promise<void> {
    const pathSegments = parseSegments(path);
    const workspace = await getWorkspace(pathSegments);
    if(workspace){
        const relativePath = pathSegments.slice(1);
        if(relativePath.length > 0){
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry){
                await directoryEntry.directory.removeEntry(directoryEntry.name, {recursive: true});
                return;
            }
        }
        else{
            for await(const name of workspace.handle.keys()){
                workspace.handle.removeEntry(name, {recursive: true});
            }
            return;
        }
    }
    throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
}

export interface GlobOptions {
    ignore?: string[];
    filesOnly?: boolean;
}

export async function* globFs(
    rootHandle: FileSystemDirectoryHandle,
    pattern: string,
    options: GlobOptions = {}
    ): AsyncGenerator<DirectoryEntry> {
    const { ignore = ['**/node_modules/**', '**/.*/**'], filesOnly = true } = options;
    const isMatch = picomatch(pattern, { dot: true });
    const isIgnored = picomatch(ignore, { dot: true });

    async function* walk(
        dirHandle: FileSystemDirectoryHandle,
        prefix: string
    ): AsyncGenerator<DirectoryEntry> {
        for await (const [name, handle] of dirHandle.entries()) {
            const relativePath = prefix ? `${prefix}/${name}` : name;

            // Prune ignored directories early to avoid unnecessary I/O
            if (isIgnored(relativePath) || (handle.kind === 'directory' && isIgnored(`${relativePath}/`))) {
                continue;
            }

            if (handle.kind === 'directory') {
                if (!filesOnly && isMatch(relativePath)) {
                yield { name: handle.name, handle: handle, directory: dirHandle };
                }
                yield* walk(handle, relativePath);
            } else if (handle.kind === 'file') {
                if (isMatch(relativePath)) {
                yield { name: handle.name, handle: handle, directory: dirHandle };
                }
            }
        }
    }

    yield* walk(rootHandle, '');
}


async function handleGlobMethod(path: string, params: Map<string, string>): Promise<GlobResult> {
    try{
        const pattern = params.get("pattern");
        const globPath = params.get("path");
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace && pattern){
            let directoryHandle: FileSystemDirectoryHandle | null = null;
            if(globPath){
                const relativeSegments = parseSegments(globPath);
                if(relativeSegments.length > 0){
                    const directoryEntry = await intakDirectoryEntry(workspace.handle, relativeSegments);
                    if(directoryEntry && directoryEntry.handle.kind == "directory"){
                        directoryHandle = directoryEntry.handle;
                    }
                    else{
                        throw new Error("Path '" + relativeSegments.join("/") + "' not found.");
                    }
                }
	            else{
	                directoryHandle = workspace.handle;
	            }
            }
            else{
                directoryHandle = workspace.handle;
            }
            if(directoryHandle){
                const result: GlobResult = {matches: []};
                for await (const directoryEntry of globFs(directoryHandle, pattern)) {
                    const directoryPath = await workspace.handle.resolve(directoryEntry.directory);
                    if(directoryPath){
                        const entryInfo = await getFileInfo(directoryPath, directoryEntry);
                        result.matches?.push(entryInfo);
                    }
                }
                return result;
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err){
        const result: GlobResult = {error: "" + err};
        return result;
    }
}

async function isBinaryFile(file: File): Promise<boolean> {
    const headBuffer = await file.slice(0, 512).arrayBuffer();
    return new Uint8Array(headBuffer).includes(0);
}

async function grepFile(workspaceHandle: FileSystemDirectoryHandle, fileHandle: FileSystemFileHandle, pattern: string, ignoreCase: boolean, matchCount: number, maxCount: number | undefined, matches: GrepMatch[]): Promise<number> {
    const file = await fileHandle.getFile();
    const isBinary = await isBinaryFile(file);
    if(!isBinary){
        const chunks = file.stream().pipeThrough(new TextDecoderStream()).pipeThrough(createLineSplitter());
        let filePath: string | null = null;
        let lineNumber: number = 0;
        for await(const lines of chunks){
            for await(const line of lines){
                let isMatch = false;
                if(ignoreCase){
                    isMatch = line.toLowerCase().includes(pattern.toLowerCase());
                }
                else{
                    isMatch = line.includes(pattern);
                }
                if(isMatch){
                    let matchPath: string | null = null;
                    if(filePath){
                        matchPath = filePath;
                    }
                    else{
                        const filePathSegments = await workspaceHandle.resolve(fileHandle);
                        if(filePathSegments){
                            filePath = filePathSegments.join("/");
                            matchPath = filePath;
                        }
                    }
                    if(matchPath){
                        const grepMatch: GrepMatch = {path: matchPath, line: lineNumber, text: line};
                        matches.push(grepMatch);
                        matchCount++;
                        if(maxCount && matchCount >= maxCount){
                            return matchCount;
                        }
                    }
                }
                lineNumber++;
            }
        }
    }
    return matchCount;
}

async function grepDirectory(
    workspaceHandle: FileSystemDirectoryHandle,
    directoryHandle: FileSystemDirectoryHandle,
    pattern: string,
    ignoreCase: boolean,
    matchCount: number,
    maxCount: number | undefined,
    matches: GrepMatch[]): Promise<number> {
    if(maxCount && matchCount >= maxCount){
        return matchCount;
    }
    for await(const [, handle] of directoryHandle.entries()){
        if(handle.kind == "file"){
            const fileHandle: FileSystemFileHandle = handle;
            matchCount += (await grepFile(workspaceHandle, fileHandle, pattern, ignoreCase, matchCount, maxCount, matches));
        }
        else{
            const nextDirectoryHandle: FileSystemDirectoryHandle = handle;
            matchCount += (await grepDirectory(workspaceHandle, nextDirectoryHandle, pattern, ignoreCase, matchCount, maxCount, matches));
        }
        if(maxCount && matchCount >= maxCount){
            break;
        }
    }
    return matchCount;
}

async function handleGrepMethod(path: string, params: Map<string, string>): Promise<GrepResult> {
    try{
        const pattern = params.get("pattern");
        const grepPath = params.get("path");
        const glob = params.get("glob");
        const maxCountParam = params.get("max_count");
        const ignoreCaseParam = params.get("ignore_case");
        const ignoreCase = ignoreCaseParam?ignoreCaseParam.toLowerCase() == "true":false;
        const maxCount: number | undefined = maxCountParam? parseInt(maxCountParam):undefined;
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace && pattern){
            let directoryHandle: FileSystemDirectoryHandle = workspace.handle;
            if(grepPath){
                const grepPathSegments = parseSegments(grepPath);
                const grepDirectoryEntry = await intakDirectoryEntry(workspace.handle, grepPathSegments);
                if(grepDirectoryEntry && grepDirectoryEntry.handle.kind == "directory"){
                    directoryHandle = grepDirectoryEntry.handle;
                }
                else{
                    throw new Error("Path '" + grepPathSegments.join("/") + "' not found.");
                }
            }
            if(directoryHandle){
                const matches: GrepMatch[] = [];
                if(glob){
                    let matchCount: number = 1;
                    for await (const directoryEntry of globFs(directoryHandle, glob)) {
                        if(directoryEntry.handle.kind == "file"){
                            const fileHandle: FileSystemFileHandle = directoryEntry.handle;
                            matchCount += (await grepFile(workspace.handle, fileHandle, pattern, ignoreCase, matchCount, maxCount, matches));
                        }
                    }
                }
                else{
                    await grepDirectory(workspace.handle, directoryHandle, pattern, ignoreCase, 0, maxCount, matches);
                }
                const result: GrepResult = {matches: matches};
                return result;
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err){
        const result: GrepResult = {error: "" + err};
        return result;
    }
}

async function handleDownloadFileMethod(path: string): Promise<FileDownloadResult> {
    try{
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            const relativePath = pathSegments.slice(1);
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry){
                if(directoryEntry.handle.kind == "directory"){
                    return {error: "is_directory"}
                }
                const fileHandle: FileSystemFileHandle = directoryEntry.handle;
                const file = await fileHandle.getFile();
                const result: FileDownloadResult = {content: await file.text()};
                return result;
            }
        }
        return {error: "file_not_found"}
    }
    catch(err){
        const result: FileDownloadResult = {error: "" + err};
        return result;
    }
}

async function handleUploadFileMethod(path: string, content: string): Promise<void> {
    const pathSegments = parseSegments(path);
    const workspace = await getWorkspace(pathSegments);
    if(workspace){
        let directoryHandle: FileSystemDirectoryHandle | null = null;
        const relativePath = pathSegments.slice(1, parseSegments.length - 1);
        const fileName: string = pathSegments[pathSegments.length - 1];
        if(relativePath.length > 0){
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry && directoryEntry.handle.kind == "directory"){
                directoryHandle = directoryEntry.handle;
            }
        }
        else{
            directoryHandle = workspace.handle;
        }
        if(directoryHandle){
            const fileHandle = await directoryHandle.getFileHandle(fileName, {create: true});
            const writable = await fileHandle.createWritable();
            (await writable).write(content).finally(() => writable.close());
        }
    }
}

async function handleWriteFileMethod(path: string, content: string): Promise<void> {
    const pathSegments = parseSegments(path);
    const workspace = await getWorkspace(pathSegments);
    if(workspace){
        let directoryHandle: FileSystemDirectoryHandle | null = null;
        const relativePath = pathSegments.slice(1, parseSegments.length - 1);
        const fileName: string = pathSegments[pathSegments.length - 1];
        if(relativePath.length > 0){
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry && directoryEntry.handle.kind == "directory"){
                directoryHandle = directoryEntry.handle;
            }
        }
        else{
            directoryHandle = workspace.handle;
        }
        if(directoryHandle){
            const fileHandle = await directoryHandle.getFileHandle(fileName, {create: true});
            const writable = await fileHandle.createWritable();
            return await writable.write(content).finally(() => writable.close());
        }
    }
    throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

async function handleExecuteCommandMethod(path: string, params: Map<string, string>): Promise<ExecuteResult> {
    const command = params.get("command");
    const timeoutParam = params.get("timeout");
    const timeout: number | undefined = timeoutParam? parseInt(timeoutParam):undefined;
    const pathSegments = parseSegments(path);
    const workspace = await getWorkspace(pathSegments);
    if(workspace && command){
        const tempDir: FileSystemDirectoryHandle = await workspace.handle.getDirectoryHandle(".tmp");
        if(tempDir){
            const timestamp: number = Date.now();
            const inputFileName = "" + timestamp + ".in";
            const outputFileName = "" + timestamp + ".out";
            const errorFileName = "" + timestamp + ".err";
            const inputFileHandle = await tempDir.getFileHandle(inputFileName, {create: true});
            const writable = await inputFileHandle.createWritable({keepExistingData:true});
            await writable.write(command).finally(() => writable.close());
            let duration = 0;
            let prevTime = Date.now();
            let inputDone = false;
            let outputDone = false;
            while(!inputDone || !outputDone){
                try{
                    await tempDir.getFileHandle(inputFileName);
                }
                catch {
                    inputDone = true;
                }
                if(inputDone){
                    try{
                        const outputFileHandle = await tempDir.getFileHandle(outputFileName);
                        const outputFile = await outputFileHandle.getFile();
                        const output = await outputFile.text();
                        const index = output.lastIndexOf("\n");
                        const errorFileHandle = await tempDir.getFileHandle(errorFileName);
                        const errorFile = await errorFileHandle.getFile();
                        const error = await errorFile.text();
                        const exitCode = parseInt(output.slice(index + 1).trim());
                        const result: ExecuteResult = {output:output.slice(0, index) + error, exit_code:exitCode};
                        await tempDir.removeEntry(outputFileName);
                        await tempDir.removeEntry(errorFileName);
                        return result;
                    }
                    catch {
                        outputDone = true;
                    }
                }
                if(timeout && duration > timeout){
                    break;
                }
                duration += (Date.now() - prevTime);
                prevTime = Date.now();
                await sleep(200);
            }
            if(!inputDone){
                await tempDir.removeEntry(inputFileName);
            }
        }
    }
    throw new Error("Path '" + path + "' not found.");
}

async function callExtensionReadMethod(path: string, context?: HostRequestContext): Promise<string> {
    const url = new URL(path);
    const cwd = url.hostname;
    const method = url.protocol.replaceAll(":", "");
    const target_path = url.pathname;
    const params = new Map<string, string>(url.searchParams.entries())
    console.log("cwd:", cwd, "method:", method, "path:", target_path, "params:", params);
    console.log("agent id:", context?.agentId, "session id:", context?.sessionId, "request id:", context?.requestId);
    let result = new Object();
    switch(method){
        case "ls":
            result = await handleLSMethod(target_path);
            break;
        case "read":
            result = await handleReadMethod(target_path, params);
            break;
        case "glob":
            result = await handleGlobMethod(target_path, params);
            break;
        case "grep":
            result = await handleGrepMethod(target_path, params);
            break;
        case "download":
            result = await handleDownloadFileMethod(target_path);
            break;
        case "execute":
            result = await handleExecuteCommandMethod(target_path, params);
            break;
    }
    return JSON.stringify(result);
}

async function callExtensionWriteMethod(path: string, content: string, context?: HostRequestContext): Promise<void> {
    const url = new URL(path);
    const cwd = url.hostname;
    const method = url.protocol.replaceAll(":", "");
    const target_path = url.pathname;
    const params = new Map<string, string>(url.searchParams.entries())
    console.log("cwd:", cwd, "method:", method, "path:", target_path, "params:", params);
    console.log("agent id:", context?.agentId, "session id:", context?.sessionId, "request id:", context?.requestId);
    switch(method){
        case "edit":
            await handleEditMethod(target_path, content, params);
            break;
        case "delete":
            await handleDeleteMethod(target_path);
            break;
        case "upload":
            await handleUploadFileMethod(target_path, content);
            break;
        case "write":
            await handleWriteFileMethod(target_path, content);
            break;
    }
}

async function readFileContent(path: string, context?: HostRequestContext): Promise<string> {
    if(isExtensionMethod(path)){
        return await callExtensionReadMethod(path)
    }
    try{
        console.log("[BEGIN]read file content:", path);
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            const relativePath = pathSegments.slice(1);
            const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
            if(directoryEntry && directoryEntry.handle.kind == "file"){
                const fileHandle: FileSystemFileHandle = directoryEntry.handle;
                const file = await fileHandle.getFile();
                console.log("agent id:", context?.agentId);
                console.log("session id:", context?.sessionId);
                console.log("request id:", context?.requestId);
                return file.text();
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err){
        console.error("read file content error:", path, err);
    }
    finally{
        console.log("[END]read file content:", path);
    }
    return "";
}

async function writeFileContent(path: string, content: string, context?: HostRequestContext): Promise<void> {
    if(isExtensionMethod(path)){
        return await callExtensionWriteMethod(path, content, context)
    }
    try {
        console.log("[BEGIN]write file content:", path);
        const pathSegments = parseSegments(path);
        const workspace = await getWorkspace(pathSegments);
        if(workspace){
            let directoryHandle: FileSystemDirectoryHandle | null = null;
            const relativePath = pathSegments.slice(1, parseSegments.length - 1);
            const fileName: string = pathSegments[pathSegments.length - 1];
            if(relativePath.length > 0){
                const directoryEntry = await intakDirectoryEntry(workspace.handle, relativePath);
                if(directoryEntry && directoryEntry.handle.kind == "directory"){
                    directoryHandle = directoryEntry.handle;
                }
            }
            else{
                directoryHandle = workspace.handle;
            }
            if(directoryHandle){
                const fileHandle = await directoryHandle.getFileHandle(fileName, {create: true});
                const writable = await fileHandle.createWritable();
                (await writable).write(content).finally(() => writable.close());
                console.log("agent id:" + context?.agentId);
                console.log("session id:" + context?.sessionId);
                console.log("request id:" + context?.requestId);
            }
        }
        throw new Error("Path '" + pathSegments.slice(1).join("/") + "' not found.");
    }
    catch(err){
        console.error("write file content error:", path, err);
    }
    finally{
        console.log("[END]write file content:", path);
    }
}

async function resolveWorkspaceHandle(directoryHandle: FileSystemDirectoryHandle): Promise<string> {
    let workspaceName = directoryHandle.name;
    let index = 0;
    let handle = directoryHandle;
    const workspaceHandles = await getHandles();
    for(const [name, workspaceHandle] of workspaceHandles){
        if(name == workspaceName){
            index++;
        }
        const relativeSegments = await workspaceHandle.resolve(handle);
        if(relativeSegments && relativeSegments.length > 0){
            handle = workspaceHandle;
        }
    }
    if(index > 0){
        workspaceName += ("(" + index + ")");
    }
    await setHandle(workspaceName, directoryHandle);
    return workspaceName;
}

export async function showDirectoryPicker(): Promise<string | null> {
    try {
        console.log("[BEGIN]show directory picker");
        const directoryHandle = await window.showDirectoryPicker({
            mode: "readwrite"
        });
        const name = await resolveWorkspaceHandle(directoryHandle);
        console.log("directory name:", name);
        return name;
    }
    catch (err) {
        console.error("show directory picker error", err);
        return null;
    }
    finally {
        console.log("[END]show directory picker");
    }
}

export async function showFilePicker(): Promise<string | null> {
    try{
        console.log("[BEGIN]show file picker");
        const fileHandles = await window.showOpenFilePicker();
        const file = await fileHandles[0].getFile();
        console.log("file name:", file.name);
        return file.name;
    }
    catch(err){
        console.error("show file picker error", err);
        return null;
    }
    finally {
        console.log("[END]show file picker");
    }
}

export function createFileSystem(): FileSystem {
    return {
        readDirectory: readDirectory,
        readFileContent: readFileContent,
        writeFileContent: writeFileContent,
    };
}