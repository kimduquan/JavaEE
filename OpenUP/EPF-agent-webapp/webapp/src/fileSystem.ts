import type {
  FileSystem,
  FileTreeNode,
  HostRequestContext,
} from '@acp-components/react';

const workspaces = new Map<string, Workspace>();

function parseSegments(path: string): string[] {
    return path.split('/');
}

async function getWorkspace(segments: string[]): Promise<Workspace | null> {
    const workspaceName = segments[0];
    if(workspaces.has(workspaceName)){
        const workspaceHandle = workspaces.get(workspaceName);
        if(workspaceHandle){
            return workspaceHandle;
        }
    }
    return null;
}

async function resolveWorkspaceDirectory(directoryHandle: FileSystemDirectoryHandle): Promise<Workspace | null> {
    for (const [, workspace] of workspaces.entries()){
        const relativeSegments = await workspace.handle.resolve(directoryHandle);
        if(relativeSegments && relativeSegments.length > 0){
            return workspace;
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

async function getDirectoryEntries(directoryHandle: FileSystemDirectoryHandle): Promise<FileTreeNode[]> {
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
    throw new Error();
}

async function readDirectory(path: string): Promise<FileTreeNode[]> {
    const segments = parseSegments(path);
    const workspace = await getWorkspace(segments);
    if(workspace){
        const relativeSegments = segments.slice(1);
        const directoryHandle = await getDirectoryHandle(workspace.handle, relativeSegments);
        if(directoryHandle){
            return await getDirectoryEntries(directoryHandle);
        }
    }
    throw new Error();
}

async function readFileContent(path: string, context?: HostRequestContext): Promise<string> {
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
                console.debug("path:" + path);
                console.debug("agent id:" + context?.agentId);
                console.debug("session id:" + context?.sessionId);
                console.debug("request id:" + context?.requestId);
                return file.text();
            }
        }
    }
    throw new Error();
}

async function writeFileContent(path: string, content: string, context?: HostRequestContext): Promise<void> {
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
                console.debug("path:" + path);
                console.debug("agent id:" + context?.agentId);
                console.debug("session id:" + context?.sessionId);
                console.debug("request id:" + context?.requestId);
                return writable.write(content).finally(() => writable.close());
            }
        }
    }
    throw new Error();
}

async function resolveWorkspaceHandle(directoryHandle: FileSystemDirectoryHandle): Promise<string> {
    let workspaceName = directoryHandle.name;
    let index = 0;
    let handle = directoryHandle;
    for(const [name, workspace] of workspaces.entries()){
        if(name == workspaceName){
            index++;
        }
        const relativeSegments = await workspace.handle.resolve(handle);
        if(relativeSegments && relativeSegments.length > 0){
            handle = workspace.handle;
        }
    }
    if(index > 0){
        workspaceName += ("(" + index + ")");
    }
    workspaces.set(workspaceName, {name: workspaceName, handle: handle});
    return workspaceName;
}

export async function showDirectoryPicker(): Promise<string | null> {
    const directoryHandle = await window.showDirectoryPicker({
        mode: "readwrite"
    });
    return await resolveWorkspaceHandle(directoryHandle);
}

export async function showFilePicker(): Promise<string | null> {
    const fileHandles = await window.showOpenFilePicker();
    const file = await fileHandles[0].getFile();
    return file.name;
}

export function createFileSystem(): FileSystem {
    return {
        readDirectory: readDirectory,
        readFileContent: readFileContent,
        writeFileContent: writeFileContent,
    };
}