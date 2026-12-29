set VITE_AGENT_URL=ws://localhost:8123/acp
set VITE_CODE_AGENT_URL=ws://localhost:8123/code/acp
::set VITE_AGENT_URL=wss://agent-192-168-1-7.nip.io/acp
::set VITE_CODE_AGENT_URL=wss://agent-192-168-1-7.nip.io/code/acp
cd acp-components
call pnpm dev --host