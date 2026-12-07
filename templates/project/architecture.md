# <project> — Architecture

Keep this current; agents read it before proposing changes.

## System overview
Components, responsibilities, and how they communicate.

## Data model
Stores, ownership, key entities, retention.

## Boundaries
What this system owns vs. what it depends on.

## Integration points
APIs, webhooks, queues, third parties.

## Operational envelope
Expected load and growth, latency and availability target, data volume, external dependencies, failure budget, on-call owner, rollback, external dependency limits and sources.

## System design
Run `system-design-review` at project start and on every triggered change. Component table: present/absent, failure removed, failure introduced, signal, owner, rollback, source. External rows need a source and date; `research pending` is a draft state only.

## Failure modes
The top failure modes and the signals that detect them.

## Non-functional
Security, tenancy, performance, observability, deployment.

## Known constraints / debt
