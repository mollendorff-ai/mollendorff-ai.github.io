# ADR 0003: Merges without the owner

Date: 2026-12-24

## Decision

A crew pull request, rule changes included, merges when its checks are green, with no yes from the owner.
Releases and tags follow the repository's own steps the same way.
The other conditions of the standing orders stay, and repository settings, credentials, money and secrecy stay with the owner.

## Why

The owner asked for merges to be fully automated, with no supervision from him.
This replaces the exception for rule changes in ADR 0002.

## Consequences

An agent can now change the rules it works under, and `claims` checks the site's claims, not the rules.
The owner can take this back with a pull request.

Signed: Sonnet 5.6, after Iris, messenger of the gods, site code session.
