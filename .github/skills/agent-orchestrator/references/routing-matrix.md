# Specialist Routing Matrix

Use the narrowest applicable set. Several skills may be relevant, but loading more skills does not improve a task unless they contribute distinct work.

| Request signal | Primary skill | Add only when needed |
|---|---|---|
| Multi-domain request, task decomposition, coordination | `agent-orchestrator` | `team-lead-manager` for planning/review gates |
| Architecture, service boundaries, API contract, ADR | `app-architect` | `devops-sre` for deployment constraints |
| Feature implementation, refactor, schema, application tests | `fullstack-builder` | `app-architect` for unresolved design; `qa-chaos-engineer` for test strategy |
| CI/CD, Vercel deployment readiness, telemetry, runbooks, SLOs | `devops-sre` | `app-architect` for application boundaries |
| Application vulnerability assessment or remediation | `appsec-guardian` | `fullstack-builder` to implement approved fixes |
| ETL/ELT, RAG, vector search, LLM evaluation/guardrails | `data-ai-engineer` | `app-architect` for broad system boundaries |
| Regression, edge cases, load/resilience/chaos tests | `qa-chaos-engineer` | `devops-sre` for telemetry and SLO evidence |

## Handoff contract

When handing off a workstream, include the user outcome, relevant paths/evidence, constraints, requested deliverable, verification expectation, and explicit stop condition. Do not include unrelated repository data or secrets. The receiving skill should report findings and changed files, not repeat completed investigations.
