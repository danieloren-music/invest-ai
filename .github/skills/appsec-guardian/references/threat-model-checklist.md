# Application Threat-Model Checklist

Use the checklist to guide inspection; mark items not applicable with a reason. A checklist is not proof of security.

## Assets and boundaries

- [ ] Sensitive data, credentials, tokens, and privileged operations are identified.
- [ ] Trust boundaries and external integrations are mapped.
- [ ] Authentication identity is distinguished from authorization to each object/action.

## Input and execution

- [ ] Inputs are validated server-side with bounds and canonicalization where needed.
- [ ] SQL/NoSQL access uses parameterized or SDK query APIs.
- [ ] Shell/process invocation is absent or uses fixed executables and argument arrays without shell interpolation.
- [ ] File paths prevent traversal and enforce allowed roots.
- [ ] Network fetches constrain scheme, destination, redirects, DNS/IP behavior, and response size.
- [ ] HTML/DOM output is escaped or sanitized; URLs use safe protocols.

## Identity, secrets, and cryptography

- [ ] Privileged keys remain server-side and are not logged or committed.
- [ ] Authorization is enforced on every sensitive API operation and tenant/object boundary.
- [ ] Cookies, tokens, CORS, CSRF, and session expiry match the deployment model.
- [ ] Cryptography uses maintained libraries and appropriate key lifecycle.

## Resilience and supply chain

- [ ] Timeouts, payload limits, rate limits, retries, and dependency failures are bounded.
- [ ] Errors and logs avoid secrets and sensitive details.
- [ ] Dependencies and build artifacts have an update/review process.
- [ ] Security tests cover the suspected failure and meaningful regression boundary.

## Finding record

For each issue record: affected asset, attacker prerequisites, evidence, impact, severity rationale, confidence, smallest safe fix, and regression test. Avoid publishing exploit instructions beyond what is necessary to explain and remediate the risk.
