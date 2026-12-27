# Agent Memory & Project Overview (AGENTS.md)

This file maintains the comprehensive documentation and learned context for the EPF Agent system.

## 🚀 Roadmap Status
We have successfully completed **Phase 1: Foundation & Assessment**. The core agent communication protocol (ACP) was established, and foundational tools were integrated. We are now actively executing **Phase 2: Infrastructure Enhancement** to scale the system.

Key improvements in this phase include: improving task persistence and optimizing agent routing.
## 📋 Agent To-Do List
| Task | Description | Phase | Priority | Status | Due | Assigned To |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **2.1.a** | Research & benchmark Vector DB solutions (e.g., Chroma, Pinecone) for best fit. | Phase 2 (Memory) | High | **Completed** | 2024-07-24 | Self |
| **2.1.b** | Implement initial Vector DB integration and context retrieval pipeline. | Phase 2 (Memory) | High | **In Progress** | - | Self |
| **2.2.a** | Define formal JSON message schema for all inter-agent communication. | Phase 2 (Communication) | High | **In Progress** | - | Self |
| **2.2.b** | Implement Supervisor-to-Worker message routing based on the new schema. | Phase 2 (Communication) | High | Pending | - | Self |
| **2.3.a** | Investigate and implement an Asynchronous Message Broker (e.g., Redis/Celery) for task queueing. | Phase 2 (Infrastructure) | Medium | Pending | - | Self |
| **3.1.a** | Develop the dynamic task-allocation logic within the `EPFSupervisorAgent`. | Phase 3 (Intelligence) | High | Pending | - | Self |
| **3.2.a** | Create the "Observer" module for output evaluation and correctness checking. | Phase 3 (Intelligence) | High | Pending | - | Self |

***

## 🏗️ Project Overview (EPF Agent)
The EPF Agent is a sophisticated, protocol-driven agent system built using LangGraph and LangChain. Its primary function is to act as an Agent Protocol Controller (APC) by managing specialized agents, handling multi-step workflows, and providing robust interaction with the file system and external skills.

- **Current Version:** 0.1.0
- **Core Architecture:** A sophisticated Supervisor-based system built on LangGraph. The `EPFSupervisorAgent` orchestrates a non-linear, feedback-driven loop involving specialized agents:
    - `EPFPlanAgent`: Focuses on defining goals, breaking down tasks into verifiable 'To-Do' lists, and defining evaluation criteria (Rubric).
    - `EPFDoAgent`: The primary executor. It handles action selection, tool usage, and integrates the execution logic into a continuous feedback loop driven by `RubricMiddleware` and the `EPFCheckAgent`.
    - `EPFCheckAgent`: Responsible for correctness and verification. It receives feedback from the execution state (including To-Do lists) and provides structured validation to the `EPFDoAgent`.
## 🐍 Technology Stack
- **Language:** Python 3.14+
- **Framework:** LangChain, LangGraph, LangChain-litellm
- **Server:** Uvicorn (via `EPFAgentServer`)
- **Communication Protocol:** MCP (Model Context Protocol) & ACP
- **State Management:** LangGraph Checkpointing (supports Redis and Memory backends).
- **Environment:** Designed to be highly configurable via environment variables.

## 🧩 Capabilities & Features
- **Filesystem Interaction:** The `EPFAgentBackend` provides an array of native file system tools (ls, read_file, glob, grep, write_file, edit_file, delete). These tools are accessed with controlled permission sets (`FilesystemPermission`) to prevent unauthorized modifications.
- **Skill Integration:** Agents can access specialized capabilities defined via the Skill Protocol (`.agents/skills`), allowing them to leverage external domains (e.g., programming, web-research) without modifying core agents.
- **State Management:** Leverages LangGraph Checkpointing for state persistence, supporting high-performance backends like Redis or local memory stores.
- **Interruption & Safety:** Robust built-in interruption handlers for sensitive file operations. Any attempt to modify the file system requires a deliberate decision point in the graph, providing a layer of safety and accountability.
## 📂 File Structure References
- **`main.py`**: The core logic containing agent definitions, backend implementations, and server setup.
- **`.agents/skills`**: Directory where custom skills are defined.
- **`AGENTS.md`**: This file serves as the master memory/documentation for the agent.
- **`pyproject.toml`**: Defines project dependencies (LangChain, LangGraph, etc.) and versioning.

## 📜 Agent Workflow
1. **Initialization:** `EPFAgentServer` starts and identifies available modes/agents.
2. **Task Request:** A user provides a task to a session.
3. **Orchestration:** The `EPFSupervisorAgent` determines which sub-agent is appropriate.
4. **Execution:** The sub-agent uses the backend tools (e.g., to read a file, or generate code).
5. **Feedback Loop:** Results are passed back through the graph state for planning, execution, and final checking.