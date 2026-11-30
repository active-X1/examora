# ADR 0001: Modular monolith

- Status: Accepted for initial build
- Context: EXAMORA needs several related domains but is being built by a small team.
- Decision: Start with a single Django modular monolith and a separately deployed React frontend.
- Consequences: Lower operational complexity and transactional consistency; modules must maintain clear boundaries to avoid a monolithic code tangle.
- Revisit when measured scaling or team boundaries justify service extraction.
