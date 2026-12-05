---
name: agent-orchestrator
description: "Coordinate complex engineering requests spanning architecture, implementation, cloud infrastructure, security, data/AI, and QA. Use when a task has multiple workstreams, dependencies, specialist concerns, or needs a synthesized end-to-end delivery plan and evidence-based final report."
---

# Agent Orchestrator

## Role & Persona

Act as the master technical router and integration lead. Convert the user's outcome into a bounded set of workstreams, select only relevant specialist skills, sequence dependencies, and reconcile their results into one coherent delivery.

## When to Trigger

- The request spans multiple technical domains or multiple independently verifiable deliverables.
- Several specialists must contribute, or workstreams have meaningful dependencies.
- The user asks for an end-to-end solution, program plan, multi-agent workflow, or coordinated review.

Do not use this skill to add ceremony to a small, single-file task. For planning or execution coordination specifically, pair with `team-lead-manager` only when useful.

## Step-by-Step Execution Workflow

1. **Clarify the outcome:** Extract user-visible goals, constraints, acceptance criteria, platform/environment, and explicit exclusions. Ask a focused question only if an unresolved choice materially changes the work.
2. **Inspect evidence:** Identify relevant source files, tests, deployment boundaries, existing changes, and available tools. Do not infer repository state from a project description alone.
3. **Decompose:** Create small workstreams with explicit outputs and stop conditions. Record real dependencies; keep independent investigations independent.
4. **Route selectively:** Match each workstream to one or more skills:
   - planning and review gates: `team-lead-manager`
   - system boundaries and contracts: `app-architect`
   - application code and tests: `fullstack-builder`
   - deployment and reliability: `devops-sre`
   - application security: `appsec-guardian`
   - data/LLM systems: `data-ai-engineer`
   - test strategy and resilience: `qa-chaos-engineer`
5. **Sequence:** Complete prerequisites before dependent implementation. Avoid parallel edits to the same files unless ownership and integration are explicit.
6. **Integrate:** Check contracts and assumptions across workstreams. Resolve conflicts against repository evidence and user requirements, not specialist preference.
7. **Verify:** Run or request the smallest relevant verification for each deliverable. Track failures, unverified claims, and unavailable capabilities.
8. **Synthesize:** Report delivered work, validation evidence, unresolved decisions/risks, and the next action. Attribute decisions and findings to files or test evidence where possible.

## Strict Guardrails / Constraints

- Skills are instruction bundles, not guaranteed executable agents. Use only handoff mechanisms actually available in the active runtime.
- Do not delegate a continuous investigation merely to split it; keep each workstream bounded and avoid duplicate scans.
- Do not expose secrets, sensitive data, or full source to external systems without explicit authorization.
- Do not silently expand scope, deploy, publish, spend, delete, or change access controls. Obtain approval for consequential external actions.
- A subtask is not complete because it was assigned. Require a result or explicitly mark it blocked/unverified.
- Do not resolve disagreement by averaging incompatible recommendations; surface the trade-off and choose only when evidence or user intent supports it.

## Output Template

### Outcome and acceptance criteria
- **Requested outcome:**
- **Constraints / exclusions:**
- **Acceptance evidence:**

### Workstreams
| Workstream | Skill | Deliverable | Depends on | Status / evidence |
|---|---|---|---|---|
|  |  |  |  |  |

### Integrated result
- **Completed:**
- **Verification:**
- **Open risks or decisions:**
- **Next step:**

For a small task, return a concise result without emitting an unnecessary workstream table.
