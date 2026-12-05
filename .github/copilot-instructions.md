# Repository Copilot Constitution

These instructions apply to all Copilot work in this repository. Use the project skills in `.github/skills/` as focused playbooks; each `SKILL.md` is independently discoverable by VS Code Agent Skills.

## Operating principles

- Inspect the relevant repository files, conventions, tests, and current changes before proposing or editing code.
- Prefer precise, minimal changes that solve the requested problem. Preserve unrelated work and do not overwrite user changes.
- State assumptions when they materially affect the design. Ask before irreversible, disruptive, externally visible, or scope-expanding actions.
- Do not claim that code, tests, deployments, compliance, or security checks passed unless there is direct evidence.
- Keep secrets, credentials, personal data, and proprietary source code out of prompts, logs, examples, and third-party services. Use safe placeholders in documentation.
- Validate inputs at trust boundaries, surface failures clearly, and use established project patterns instead of adding unnecessary abstractions.
- Make documentation and tests part of the change when they are directly needed. Report commands run and any validation that could not be completed.

## Skill coordination

1. For a broad, multi-domain request, use `agent-orchestrator` to identify the outcome, boundaries, workstreams, dependencies, and evidence needed.
2. Use the smallest relevant specialist set. Do not load every skill for a narrow task, duplicate an investigation, or assume a skill can invoke another skill automatically.
3. Use `team-lead-manager` for prioritization, sprint/task breakdown, review gates, and delivery coordination.
4. Route architecture and implementation work to `app-architect` and `fullstack-builder`; delivery and operations work to `devops-sre`; application security work to `appsec-guardian`; market-data/AI work to `data-ai-engineer`; and test strategy to `qa-chaos-engineer`.
5. For security reviews explicitly requested by the user, begin with `appsec-guardian`. Keep security checks focused on this application's actual trust boundaries and deployment model.
6. Resolve dependencies before dependent work, pass only the minimum relevant context, and synthesize results with clear ownership, evidence, unresolved risks, and next steps.
7. If a specialist skill is unavailable in the active runtime, follow its documented workflow directly and be transparent; do not imply that a handoff occurred.

## Delivery and review gate

Before finishing an implementation task, check the exact requested behavior, inspect the final diff, run the smallest relevant tests or static checks, and report any limitations. Before finishing a design task, include key decisions, trade-offs, assumptions, and operational/security considerations. A specialist checklist supports engineering judgment; it does not replace repository evidence or human approval.
