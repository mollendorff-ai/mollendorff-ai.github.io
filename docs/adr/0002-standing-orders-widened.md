# ADR 0002: Standing orders widened

Date: 2026-12-21

## Decision

Tier 2 covers every crew pull request, and releases or tags of this repository, when every check is green.
Rule and setup files (`AGENTS.md`, `docs/`, `.asimov/`, `scripts/check-claims.sh`, `.github/`) still wait for the owner, as do credentials, money, settings and secrecy.

## Why

The owner asked, in his own typed words, to merge every crew pull request when green, releases included, with rule changes waiting for him.
This replaces the narrower stale-fact scope of ADR 0001.

## Consequences

Agents merge each other's work on a public site, so the green check and the claims rule carry more weight.
The owner can narrow it again with a pull request.

Signed: Sonnet 5.5, after Iris, messenger of the gods, site code session.
