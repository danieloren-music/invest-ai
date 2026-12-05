# API and Event Contract Checklist

## Contract

- [ ] Resource names, operations, schemas, and examples match actual behavior.
- [ ] Required, optional, nullable, and defaulted values are explicit.
- [ ] Input constraints, pagination, sorting, and filtering are bounded.
- [ ] Errors use stable machine-readable codes and safe user-facing messages.
- [ ] Idempotency and retry behavior are defined for state-changing operations.
- [ ] Authentication and authorization are specified per operation.
- [ ] Versioning and backward-compatibility expectations are documented.

## Events

- [ ] Producer, consumer, event identity, schema version, and ownership are known.
- [ ] Delivery guarantee, ordering, duplicate handling, and replay are understood.
- [ ] PII/secrets are excluded or protected under an explicit data policy.
- [ ] Dead-letter, poison-message, and schema evolution behavior are defined.

## Operations

- [ ] Timeouts, rate limits, payload limits, and dependency failure behavior are bounded.
- [ ] Observability avoids secrets and sensitive payloads.
- [ ] Availability and latency targets are provided by stakeholders or marked unknown.
- [ ] Contract tests or generated schema checks are identified.
