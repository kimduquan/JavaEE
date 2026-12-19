set VITE_AGENT_URL=wss://agent-192-168-1-7.nip.io/acp/ws
cd acp-components
call git clean -f -d .
call pnpm install
call pnpm build
call pnpm lint

cd examples/demo
call git clean -f -d .
call pnpm install
call pnpm build