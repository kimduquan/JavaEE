# AGENTS Project Documentation

## 🚀 Overview

The **EPF Agent Framework** is an advanced, highly modular, and extensible AI Agent system designed for complex, multi-step autonomous task execution. It leverages state-of-the-art AI orchestration tools to create agents capable of planning, executing, evaluating, and self-reflectng on tasks.

### Key Objectives
- **Autonomy**: Enable agents to operate with minimal human intervention.
- **Composability**: Allow the orchestration of multiple specialized sub-agents under a central supervisor.
- **Verifiability**: Provide built-in planning and evaluation loops (To-Do lists and Rubrics).

## ⚙️ Architecture and Technology Stack

### 🏗️ Architecture
The framework adopts a modular, layered architecture:
1.  **Core Agents**: Logic for task processing and execution (EPFAgent).
2.  **Orchestration**: The EPFSupervisorAgent manages and coordinates a list of specialized sub-agents.
3.  **State/Persistence**: Relies on **LangGraph** for stateful execution and uses **Redis** for checkpointing and session storage.
4.  **API/Interface**: Exposes functionality via an ASGI application (Starlette/Uvicorn) handled by main.py.

### 🛠️ Technology Stack
- **Language**: Python
- **AI Orchestration**: LangChain, LangGraph
- **API Framework**: Starlette (as part of the ASGI app)
- **Persistence**: Redis (for state, session context, and checkpointers)
- **LLMs**: Integrates various LLM providers (via ChatLiteLLM) based on environment configuration.

## 🧩 Core Components

### 👤 Agents
- **EPFAgent**: The primary execution unit. It is configured with tools, skills, and a system prompt, and manages its own internal state and middleware.
- **EPFSupervisorAgent**: Acts as the conductor, responsible for spawning and coordinating a list of specialized EPFBaseAgent instances.
- **SubAgent / CompiledSubAgent**: Abstract representations of an agent's runnable logic within the LangGraph execution flow.

### 🧠 Planning and Control
The framework includes dedicated mechanisms for task management, which are accessible via internal tools (write_todos, write_rubric):
- **EPFPlan**: A central object used to structure the agent's roadmap.
- **Task Tracking**: An atomic To-Do mechanism, managed via write_todos, allows the agent to create, track, and update its progress list.
- **Evaluation**: A Rubric mechanism, managed via write_rubric, defines the success criteria that the agent must meet upon completion of a task or sub-task.

### ⚙️ Operational Details
- **Execution**: The system is typically run by starting the ASGI server via main.py (uvicorn).
- **Configuration**: Environment variables are used extensively (config.py) to toggle features (e.g., REDIS_ENABLE, DEBUG, LLM_API_KEY).
- **Tools & Skills**: Agents gain capabilities through both built-in, defined LangChain tools and specialized external skills retrieved via the MCP (Multi-Agent Coordination Platform).
- **Filesystem**: Provides a managed filesystem interface allowing agents to interact with the filesystem, with permissions enforced at the middleware level.