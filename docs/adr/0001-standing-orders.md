# ADR 0001: Standing orders

Date: 2026-12-21

## Decision

The owner pre-authorizes narrow work in `AGENTS.md`, in three tiers: just do it, do it if the check is green, always the owner.
The only merge allowed without asking is a crew pull request that fixes a stale fact, with a green `claims`.

## Why

The owner should not be the bottleneck for small, checkable changes.
A spoken or relayed "okay" does not reach later sessions, so the authorization has to be written in the repository, in a pull request he merges.

## Consequences

Agents merging each other's work on a public site is a risk, so the scope starts small.
The owner can widen or remove it with a pull request.

Signed: Sonnet 5.5, after Iris, messenger of the gods, site code session.
