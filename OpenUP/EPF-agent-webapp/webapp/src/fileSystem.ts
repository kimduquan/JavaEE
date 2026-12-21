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

async function resolveWorkspaceDirectory(directoryHandle: FileSystemDirectoryHandle): Promise<Workspace | null> {
    const handles = await getHandles();
    for await (const [name, handle] of handles){
        const relativeSegments = await handle.resolve(directoryHandle);
        if(relativeSegments && relativeSegments.length > 0){
            return {name: name, handle: handle};
        }
    }
    return null;
}

async function getDirectoryHandle(workspaceHandle: FileSystemDirectoryHandle, relativeSegments: string[]): Promise<FileSystemDirectoryHandle | null> {
    let parentHandle = workspaceHandle;
    for(const segment in relativeSegments){
        let childrenHandle: FileSystemDirectoryHandle | null = null;
        for await(const [name, entry] of parentHandle.entries()){
            if(name == segment){
                switch(entry.kind){
                    case 'directory':
                        childrenHandle = entry;
                        break;
                    case 'file':
                        break;
                }
                break;
            }
        }
        if(childrenHandle){
            parentHandle = childrenHandle;
        }
        else{
            break;
        }
    }
    return null;
}

interface Workspace {
    handle: FileSystemDirectoryHandle,
    name: string
}

async function getDirectoryEntries(directoryHandle: FileSystemDirectoryHandle): Promise<FileTreeNode[] | null> {
    const workspace = await resolveWorkspaceDirectory(directoryHandle);
    if(workspace){
        const workspaceSegments = await workspace.handle.resolve(directoryHandle);
        if(workspaceSegments){
            const entries: FileTreeNode[] = [];
            for await(const [, entry] of directoryHandle.entries()){
                const relativeSegments = await directoryHandle.resolve(entry);
                if(relativeSegments){
                    const entrySegments: string[] = [];
                    entrySegments.push(workspace.name);
                    const entryPath = entrySegments.concat(workspaceSegments).concat(relativeSegments).join('/');
                    entries.push({
                        name: entry.name,
                        kind: entry.kind,
                        path: entryPath
                    });
                }
            }
            return entries;
        }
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
                const entries = await getDirectoryEntries(directoryHandle);
                if(entries){
                    console.log("read directory", path);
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

async function readFileContent(path: string, context?: HostRequestContext): Promise<string> {
    try{
        console.log("[BEGIN]read file content:", path);
        const segments = parseSegments(path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeParentSegments = segments.slice(1, segments.length - 1);
            const directoryHandle = await getDirectoryHandle(workspace.handle, relativeParentSegments);
            if(directoryHandle){
                const fileName = segments[segments.length -1];
                const fileHandle = await directoryHandle.getFileHandle(fileName);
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
    try {
        console.log("[BEGIN]write file content:", path);
        const segments = parseSegments(path);
        const workspace = await getWorkspace(segments);
        if(workspace){
            const relativeParentSegments = segments.slice(1, segments.length - 1);
            const directoryHandle = await getDirectoryHandle(workspace.handle, relativeParentSegments);
            if(directoryHandle){
                const fileName = segments[segments.length -1];
                const fileHandle = await directoryHandle.getFileHandle(fileName);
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