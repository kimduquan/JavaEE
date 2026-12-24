set VITE_AGENT_URL=wss://agent-192-168-1-7.nip.io/acp
::set VITE_AGENT_URL=wss://agent./acp
::set VITE_AGENT_URL=wss://agent./acp
cd acp-components
call git clean -f -d .
call pnpm install
call pnpm build
call pnpm lint

cd examples/demo
call git clean -f -d .
call pnpm install
call pnpm install idb-keyval
call pnpm add -D @types/wicg-file-system-access
call pnpm install picomatch
call pnpm add -D @types/picomatch
call pnpm build