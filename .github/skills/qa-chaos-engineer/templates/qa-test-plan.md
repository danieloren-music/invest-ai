# QA and Resilience Test Plan

## Scope and safety

- **Feature / service:**
- **Environment:** Local | isolated test | staging | production (production requires explicit approval)
- **Out of scope:**
- **Abort conditions / owner:**

## Acceptance criteria

- [ ] <Observable expected behavior>
- [ ] <Input boundary or failure behavior>
- [ ] <Recovery / user-visible error behavior>

## Test matrix

| Scenario | Layer | Data / setup | Expected evidence | Automation |
|---|---|---|---|---|
| Normal flow |  |  |  |  |
| Boundary / invalid input |  |  |  |  |
| Dependency failure |  |  |  |  |
| Retry / duplicate / concurrency |  |  |  |  |
| Recovery / rollback |  |  |  |  |

## Performance or fault injection (if approved)

- **Workload / fault:**
- **Baseline and measurable threshold:**
- **Blast radius and duration:**
- **Monitoring and abort signal:**
- **Recovery / cleanup:**

## Results

- **Commands / environment:**
- **Pass / fail / skipped:**
- **Artifacts and limitations:**
