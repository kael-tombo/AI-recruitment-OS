# ADR 0001 — Fail-closed capability gates for AI and code execution

- Status: Accepted
- Date: 2026-12-13

## Context

The repository defaulted to mock LLM completions and ran candidate code in a
host subprocess. Both behaviours can produce results that look real while no
real model or isolated runner was involved. That breaks the evidence-first
premise and is a direct security risk.

## Decision

1. Mock model output is a development aid. `LLM_ALLOW_MOCK` defaults to `False`.
   `resolve_allow_mock` returns `False` in production even if configuration or a
   caller asks for `True`. Mock responses are tagged `"mock": true`.
2. When no provider is reachable and mocks are off, the router raises
   `LLMUnavailable`. Callers must show an unavailable state, not a score.
3. Code execution is off by default (`CODE_EXECUTION_ENABLED=false`) and cannot
   be enabled in production. `CodeSandbox` returns `status: "unavailable"`.
4. Assessment endpoints return an explicit unavailable response. They never
   return synthetic test results.

## Consequences

- Some demo flows stop working without keys. This is intended.
- Tests that need execution opt in explicitly (`CodeSandbox(enabled=True)`).
- Every new capability that needs a provider must declare its unavailable state.
