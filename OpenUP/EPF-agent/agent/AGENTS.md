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

### 👤 Agents: The Core Executive Units
The EPF Framework utilizes a multi-tiered agent hierarchy to handle tasks ranging from simple execution to complex, multi-stage project management.

#### 1. EPFAgent (The Executor / Work Unit)
The **EPFAgent** serves as the fundamental execution unit of the entire framework. It is designed to be a highly capable, self-contained worker.

*   **Role**: Its primary function is to receive a specific task or sub-task and execute it autonomously. It is responsible for planning steps, utilizing available tools and skills, and ensuring that the intermediate state is updated correctly.
*   **Capabilities**: Every `EPFAgent` instance is configured with a detailed system prompt, a specific set of accessible tools, and a library of defined skills (either built-in or externally retrieved via the MCP).
*   **State Management**: It maintains its own internal execution state, tracking its progress against assigned goals and managing any dependencies required to complete its assigned segments.

#### 2. EPFSupervisorAgent (The Orchestrator / Conductor)
The **EPFSupervisorAgent** is the strategic conductor of the EPF Framework. It operates at a higher level of abstraction, managing the entire workflow rather than executing low-level steps itself.

*   **Role**: It acts as the primary dispatcher. When a large, complex task is assigned, the Supervisor Agent is responsible for breaking it down (task decomposition), defining the overall execution roadmap (EPFPlan), and coordinating the activation and sequencing of specialized sub-agents.
*   **Functionality**: It maintains the high-level logic, delegating execution to the appropriate `EPFAgent` instances, monitoring their progress, and implementing the overall feedback and reflection loops. It ensures that the system adheres to defined rubrics throughout the process.

#### 3. SubAgent / CompiledSubAgent (The Specialized Unit)
This concept refers to custom, specialized agents that are defined outside of the core structural classes (EPFAgent/EPFSupervisorAgent). These are the domain-specific experts.

*   **Instantiation & Definition**: A `SubAgent` is essentially a class or function that encapsulates expertise in a very narrow domain (e.g., a "Data Analysis Specialist Agent," a "Code Review Specialist Agent," or a "Market Research Specialist Agent"). These are custom implementations built using the EPFAgent architecture, allowing them to be tailored with unique prompts, tools, and skill sets.
*   **Utilization within LangGraph**: When the EPFSupervisorAgent decides that a specific part of the task requires expertise—say, generating a complex visualization—it does not attempt the task itself. Instead, it directs the LangGraph state transition to invoke the SubAgent's logic.
    *   The `SubAgent` is instantiated or retrieved within the LangGraph flow's state machine.
    *   It is treated as a callable node in the graph.
    *   Its inputs are provided by the Supervisor (context, task description), and its outputs (results, next steps) are fed back into the main graph state for the Supervisor to process.
*   **Key Advantage**: This pattern allows the system to remain robust and scalable; you can add infinite new domain-specific agents without altering the core logic of the EPFSupervisorAgent.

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