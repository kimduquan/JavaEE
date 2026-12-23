import type {
  FileSystem,
  FileTreeNode,
  HostRequestContext,
} from '@acp-components/react';
import { get, set, entries, createStore } from 'idb-keyval';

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
    return path.split('/');
}

async function getWorkspace(segments: string[]): Promise<Workspace | null> {
    const workspaceName = segments[0];
    const handle = await getHandle(workspaceName);
    if(handle){
        return { name: workspaceName, handle: handle };
    }
    return null;
}

async function getDirectoryHandle(workspaceHandle: FileSystemDirectoryHandle, relativeSegments: string[]): Promise<FileSystemDirectoryHandle | null> {
    if(relativeSegments.length == 0){
        return workspaceHandle;
    }
    let directoryHandle = workspaceHandle;
    for(let i = 0; i < relativeSegments.length; i++){
        const relativeSegment = relativeSegments[i];
        console.log("relative path:", relativeSegment);
        let entryHandle: FileSystemDirectoryHandle | null = null;
        for await(const [name, entry] of directoryHandle.entries()){
            if(name == relativeSegment){
                switch(entry.kind){
                    case 'directory':
                        entryHandle = entry;
                        break;
                    case 'file':
                        break;
                }
                break;
            }
        }
        if(entryHandle){
            directoryHandle = entryHandle;
        }
        else{
            return null;
        }
    }
    return directoryHandle;
}

async function getDirectoryEntry(workspaceHandle: FileSystemDirectoryHandle, relativeSegments: string[]): Promise<FileSystemDirectoryHandle | FileSystemFileHandle | null> {
    if(relativeSegments.length == 0){
        return workspaceHandle;
    }
    let directoryHandle = workspaceHandle;
    let directoryEntry: FileSystemDirectoryHandle | FileSystemFileHandle | null = null;
    for(let i = 0; i < relativeSegments.length; i++){
        const relativeSegment = relativeSegments[i];
        console.log("relative path:", relativeSegment);
        directoryEntry = null;
        for await(const [name, entry] of directoryHandle.entries()){
            if(name == relativeSegment){
                directoryEntry = entry;
                break;
            }
        }
        if(directoryEntry){
            switch(directoryEntry.kind){
                case 'directory':
                    directoryHandle = directoryEntry;
                    break;
                case 'file':
                    if(i < relativeSegments.length - 1){
                        return null;
                    }
                    break;
            }
        }
        else{
            return null;
        }
    }
    return directoryEntry;
}

interface Workspace {
    handle: FileSystemDirectoryHandle,
    name: string
}

async function getDirectoryEntries(workspace: Workspace, directoryHandle: FileSystemDirectoryHandle): Promise<FileTreeNode[] | null> {
    const directorySegments = await workspace.handle.resolve(directoryHandle);
    if(directorySegments){
        const entries: FileTreeNode[] = [];
        for await(const [, entry] of directoryHandle.entries()){
            const relativeSegments = await directoryHandle.resolve(entry);
            if(relativeSegments){
                const entrySegments: string[] = [];
                entrySegments.push(workspace.name);
                const entryPath = entrySegments.concat(directorySegments).concat(relativeSegments).join('/');
                entries.push({
                    name: entry.name,
                    kind: entry.kind,
                    path: entryPath,
                });
                console.log("entry:", entryPath);
            }
        }
        return entries;
    }
    return null;
}

async function getDirectoryItems(workspace: Workspace, directoryHandle: FileSystemDirectoryHandle): Promise<FileInfo[] | null> {
    const directorySegments = await workspace.handle.resolve(directoryHandle);
    if(directorySegments){
        const items: FileInfo[] = [];
        for await(const [, entry] of directoryHandle.entries()){
            const relativeSegments = await directoryHandle.resolve(entry);
            if(relativeSegments){
                const entrySegments: string[] = [];
                entrySegments.push(workspace.name);
                const entryPath = entrySegments.concat(directorySegments).concat(relativeSegments).join('/');
                if(entry.kind == "file"){
                    const fileHandle: FileSystemFileHandle = entry;
                        const file = await fileHandle.getFile();
                        items.push({
                            path: entryPath,
                            is_dir: false,
                            size: file.size,
                            modified_at: ""  + file.lastModified
                        });
                }
                else if(entry.kind == "directory"){
                    items.push({
                            path: entryPath,
                            is_dir: true,
                        });
                }
                console.log("item:", entryPath);
            }
        }
        return items;
    }
    return null;
}

async function readDirectory(path: string): Promise<FileTreeNode[]> {
    try{
        console.log("[BEGIN]read directory:", path);
        const segments = parseSegments(path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeSegments = segments.slice(1);
            const directoryHandle = await getDirectoryHandle(workspace.handle, relativeSegments);
            if(directoryHandle){
                const entries = await getDirectoryEntries(workspace, directoryHandle);
                if(entries){
                    console.log("read directory entries:", path, entries.length);
                    return entries;
                }
            }
        }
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

async function handleLSMethod(cwd: string, path: string): Promise<LsResult> {
    try{
        const segments = parseSegments(cwd + path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeSegements = parseSegments(path);
            const directoryHandle = await getDirectoryHandle(workspace.handle, relativeSegements);
            if(directoryHandle){
                const entries = await getDirectoryItems(workspace, directoryHandle);
                if(entries){
                    const result: LsResult = {entries: entries};
                    return result;
                }
            }
        }
        throw new Error("Path '" + path + "' not found.");
    }
    catch(err){
        const result: LsResult = {error: "" + err};
        return result;
    }
}

async function handleReadMethod(cwd: string, path: string, params: Map<string, string>): Promise<ReadResult> {
    try{
        const offsetParam = params.get("offset");
        const offset: number = offsetParam?parseInt(offsetParam):0;
        const limitParam = params.get("limit");
        const limit: number = limitParam?parseInt(limitParam):2000;
        const segments = parseSegments(cwd + path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeParentSegments = segments.slice(1, segments.length - 1);
            const parentHandle = await getDirectoryHandle(workspace.handle, relativeParentSegments);
            if(parentHandle){
                const fileName = segments[segments.length -1];
                console.log("file name:", fileName);
                const fileHandle = await parentHandle.getFileHandle(fileName);
                if(fileHandle){
                    const file = await fileHandle.getFile();
                    const lines = file.stream().pipeThrough(new TextDecoderStream());
                    const content: string[] = [];
                    let index = 0;
                    let count = 0;
                    let startLine = 0;
                    let endLine = 0;
                    let next_offset = 1;
                    for (const line in lines){
                        let ignored = false;
                        if(index < offset){
                            ignored = true;
                        }
                        if(count >= limit){
                            ignored = true;
                        }
                        if(!ignored){
                            if(content.length == 0){
                                startLine = index + 1;
                            }
                            content.push(line);
                            count++;
                            endLine++;
                            next_offset++;
                        }
                        index++;
                    }
                    const result: ReadResult = {
                        file_data: {content: content.join('\n'), encoding: "utf-8", modified_at: "" + file.lastModified},
                        total_lines: count,
                        start_line: startLine,
                        end_line: endLine,
                        next_offset: next_offset,
                        no_lines_requested: count == 0
                    };
                    return result;
                }
            }
        }
        throw new Error("Path '" + path + "' not found.");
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

async function handleEditMethod(cwd: string, path: string, content: string, params: Map<string, string>): Promise<EditResult> {
    try{
        const imput = JSON.parse(content) as EditInput;
        const replaceAllParam = params.get("replace_all");
        const oldString: string[] = imput.old_string.split("\n");
        const newString: string[] = imput.new_string.split("\n");
        const replaceAll: boolean = replaceAllParam?replaceAllParam == "true": false;
        const segments = parseSegments(cwd + path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeParentSegments = segments.slice(1, segments.length - 1);
            const parentHandle = await getDirectoryHandle(workspace.handle, relativeParentSegments);
            if(parentHandle){
                const fileName = segments[segments.length -1];
                console.log("file name:", fileName);
                const fileHandle = await parentHandle.getFileHandle(fileName);
                if(fileHandle){
                    const file = await fileHandle.getFile();
                    const lines = file.stream().pipeThrough(new TextDecoderStream());
                    const newConent: string[] = [];
                    let matchingLineIt = oldString.entries();
                    let matchedLines: string[] = [];
                    let matching: boolean = true;
                    for(const line in lines){
                        if(matching){
                            const matchingLine = matchingLineIt.next();
                            if(matchingLine.value){
                                if(line == matchingLine.value[1]){
                                    matchedLines.push(line);
                                }
                                else{
                                    for(const matchedLine in matchedLines){
                                        newConent.push(matchedLine);
                                    }
                                    newConent.push(line);
                                    matchedLines = [];
                                    matchingLineIt = oldString.entries();
                                }
                            } // matched all line
                            else{
                                for(const newLine in newString){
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
                    const writable = await fileHandle.createWritable();
                    await writable.write(newConent.join("\n")).finally(() => writable.close());
                }
            }
        }
        throw new Error("Path '" + path + "' not found.");
    }
    catch(err) {
        const result: EditResult = {error: "" + err};
        return result;
    }
}

async function handleDeleteMethod(cwd: string, path: string): Promise<void> {
    const segments = parseSegments(cwd + path);
    const workspace = await getWorkspace(segments);
    if(workspace){
        const relativeParentSegments = segments.slice(1, segments.length - 1);
        const fileName = segments[segments.length -1];
        const parentHandle = await getDirectoryEntry(workspace.handle, relativeParentSegments);
        if(parentHandle && parentHandle.kind == "directory"){
            await parentHandle.removeEntry(fileName, {recursive: true});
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
            result = await handleLSMethod(cwd, target_path);
            break;
        case "read":
            result = await handleReadMethod(cwd, target_path, params);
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
            await handleEditMethod(cwd, target_path, content, params);
            break;
        case "delete":
            await handleDeleteMethod(cwd, target_path);
            break;
    }
}

async function readFileContent(path: string, context?: HostRequestContext): Promise<string> {
    if(isExtensionMethod(path)){
        return await callExtensionReadMethod(path)
    }
    try{
        console.log("[BEGIN]read file content:", path);
        const segments = parseSegments(path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeParentSegments = segments.slice(1, segments.length - 1);
            const parentHandle = await getDirectoryHandle(workspace.handle, relativeParentSegments);
            if(parentHandle){
                const fileName = segments[segments.length -1];
                console.log("file name:", fileName);
                const fileHandle = await parentHandle.getFileHandle(fileName);
                if(fileHandle){
                    const file = await fileHandle.getFile();
                    console.log("path:", path);
                    console.log("agent id:", context?.agentId);
                    console.log("session id:", context?.sessionId);
                    console.log("request id:", context?.requestId);
                    return file.text();
                }
            }
        }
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
        const segments = parseSegments(path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeParentSegments = segments.slice(1, segments.length - 1);
            const parentHandle = await getDirectoryHandle(workspace.handle, relativeParentSegments);
            if(parentHandle){
                const fileName = segments[segments.length -1];
                console.log("file name:", fileName);
                const fileHandle = await parentHandle.getFileHandle(fileName);
                if(fileHandle){
                    const writable = await fileHandle.createWritable();
                    console.log("path:" + path);
                    console.log("agent id:" + context?.agentId);
                    console.log("session id:" + context?.sessionId);
                    console.log("request id:" + context?.requestId);
                    return writable.write(content).finally(() => writable.close());
                }
            }
        }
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