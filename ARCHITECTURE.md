SupportOps – System Architecture
1. Architecture Overview
SupportOps is organized into layers that separate the client interface, orchestration logic, prompt management, LLM communication, and supporting tools and data.
```mermaid
flowchart TD
    A[Client Layer<br/>task1.py · cli.py]
    B[Orchestration Layer<br/>tools.py]
    B.1[Structured Output Component<br/>classifier.py]
    C[Prompt Layer<br/>v1_support_draft.md<br/>v2_support_draft.md<br/>v3_support_draft.md<br/>v4_support_draft.md]
    D[LLM Client Layer<br/>llm_client.py]
    E[Tools and Data Layer<br/>lookup_invoice · search_kb<br/>tickets.json]

    A --> B
    B -- > B.1
    B.1 --> C
    C --> D
    D --> E
```
2. Component Responsibilities
Layer	Components	Responsibility
Client	task1.py, cli.py	Provides the entry points for running SupportOps tasks, accepting user input, and presenting the result.
Orchestration	tools.py	Coordinates the workflow: prepares the request, selects or loads the appropriate prompt version, invokes the LLM client, and manages the use of supporting tools.
Prompt	prompts/v1_support_draft.md through prompts/v4_support_draft.md	Stores versioned prompt definitions. Each version can capture changes to instructions, response structure, or behavior while keeping prompt changes separate from application code.
LLM client	llm_client.py	Centralizes communication with the language model, including model configuration, request construction, response handling, and usage information.
Tools and data	lookup_invoice, search_kb, tickets.json	Supplies business context to the workflow. lookup_invoice retrieves invoice information, search_kb searches the knowledge base, and tickets.json provides ticket data.


3. Request Flow
1. A user starts a task through task1.py or the command-line interface in cli.py.
2. tools.py receives the request and coordinates the workflow.
3. The orchestration layer loads the selected version of the support prompt from the prompts/ directory.
4. llm_client.py sends the prompt and relevant context to the configured language model.
5. The workflow uses supporting tools and data—such as lookup_invoice, search_kb, and tickets.json—to obtain the information needed to answer the ticket.
6. The generated response is returned through the client entry point.
4. Observability
SupportOps records operational and model-usage information so that each request can be monitored and investigated. Useful fields include the prompt version, model temperature, token usage, request latency, and estimated cost.

Example log entry:
prompt_version=v1 temp=0.3 tokens=175 latency=2.45s cost=$0.000061
These fields help with:
- Traceability: Identify which prompt version produced a response.
- Performance monitoring: Track request latency and investigate slow requests.
- Usage monitoring: Review token consumption and estimated model cost.
- Prompt evaluation: Compare behavior and usage across prompt versions.
5. Guardrails
SupportOps uses a system-level instruction as a prompt-based guardrail. It establishes the boundaries the model should follow when generating support responses.

Example system instruction:
You are SupportOps. Answer only using the provided context. Do not invent links or information. Cite the sources used in your response.

This instruction is intended to keep responses grounded in the supplied ticket and supporting context, prevent fabricated links or unsupported claims, and require source citations.

Note: A system prompt is a prompt-level safeguard. For stronger guarantees, the application can also validate citations, links, and required response fields before returning an answer.
6. Design Summary
The architecture separates user interaction, workflow orchestration, prompt versioning, model communication, and business-data access. This makes the application easier to maintain and debug, allows prompt versions to evolve independently of the code, and provides visibility into model usage and request performance.