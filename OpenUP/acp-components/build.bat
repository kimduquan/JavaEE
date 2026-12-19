set VITE_AGENT_URL=ws://localhost:8123/acp/ws
cd acp-components
call git clean -f -d .
call pnpm install

call pnpm build

call pnpm lint