# Architecture and trust boundaries

A single operator starts one local process. The browser communicates with the local API. Simulation and live execution share the planner and use different adapters and databases.

~~~mermaid
sequenceDiagram
    actor Operator
    participant UI as React client
    participant API as Local API
    participant P as Planner
    participant E as Engine
    participant A as Selected adapter
    participant DB as SQLite
    Operator->>UI: Describe a task
    UI->>API: Authenticated request
    API->>P: Validate request and resolve context
    alt Missing parameters
        P-->>UI: Ask for the missing fields
    else Typed steps
        P->>E: Ordered plan
        E->>A: Inspect existing state
        E->>DB: Save preview and digest
        E-->>UI: Show dependencies and evidence
        Operator->>UI: Review and approve
        UI->>E: Approval with digest and confirmation
        E->>E: Check age, actor, target and digest
        loop Each eligible step
            E->>A: Recheck, apply if needed and inspect
            E->>DB: Record result or stop condition
        end
        DB-->>API: Current plan and events
        API-->>UI: Server-sent events
    end
~~~

## Components

| Source | Responsibility |
| --- | --- |
| `launch.py`, `angel/api.py` | Reserve the loopback socket, generate the session, choose one adapter and serve built assets and the API |
| `ui/main.tsx`, `ui/data.ts` | Bilingual interface, task examples, session handling, evidence and export |
| `angel/language.py`, `classifier.py`, `company.py` | Parse clauses, match read tasks, maintain conversation context and expand company requests |
| `angel/providers.py`, `offline.py` | Optional constrained intent classification and local inference lifecycle |
| `angel/catalog.py`, `engine.py` | Enforce typed fields, order dependencies, serialize execution and manage preview validity |
| `angel/adapters.py`, `storage.py`, `migrations.py` | Select the simulator or guest, persist plans and migrate local state |
| `angel/desktop.py`, `enrollment.py`, `windows_worker.py`, `Guest.ps1` | Obtain local consent, bind enrollment, invoke fixed operations and report diagnostics |

The launch link carries a random capability in its fragment. The client uses tab session storage and removes the visible fragment. The API checks the Host header, Origin when present and the bearer value. Treat the browser, console and workstation as trusted. A session has one operator and no per-user permission model.

A read classifier uses character trigrams. Optional remote classifiers receive terms reconstructed from a restricted vocabulary. Local Qwen can see names and clauses. Output is validated against supported kinds and local checks. No model writes shell commands for the worker to execute.

## API surface

All paths below require the launch session. A preview can return a clarification, a blocked plan or a plan eligible for review.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/state` | Facts, history and planner availability |
| POST | `/api/plans` | Interpret a request and inspect state |
| GET | `/api/plans/{id}` | Inspect a saved plan |
| POST | `/api/plans/{id}/approve` | Validate approval and start execution |
| POST | `/api/plans/{id}/cancel` | Cancel an unstarted preview |
| POST | `/api/plans/{id}/replan` | Recheck eligible stopped plans |
| GET | `/api/plans/{id}/events` | Stream progress via server-sent events |

Previews expire at approval after 15 minutes. The engine checks the reviewed digest and requires an extra confirmation for higher-impact actions. Existing state may be skipped. A failed or interrupted plan can leave earlier changes in place. Replanning creates a new approval decision. Simulation results are labeled separately.

## Windows boundary

The frozen server application selects enrollment on Windows Server. The server launcher verifies files against an embedded manifest. The frozen worker path checks the SHA-256 digest of `Guest.ps1`. Source mode relies on the integrity of the checkout. The worker checks the OS build, product type, local administrator token, machine name and installation binding. It accepts connected adapters. Isolation is an operator responsibility.

A database migration checks schema compatibility before use. SQLite is local and unencrypted. Back up closed files and preserve the guest database across a restart. See [server recovery](SERVER.md) and [security limitations](../SECURITY.md).
