# ADR 0004: The home page is about the Argonauts

Date: 2026-12-27

Status: decided by the owner on 2026-12-27.

## Decision

1. The home page presents the crew first, then The Oak and Agora, with Forge as one of the projects.
2. The old home page, which was about Forge, is kept whole at `/about-forge/` and `/fr/a-propos-de-forge/`.
3. The question pages stay where they are.
4. The two fonts of the new page are served from this site.

## Why

The owner points people to mollendorff.ai as the home of the Argonauts, and the site was about Forge alone.

The Forge page can't be at `/forge/`.
The repository `forge` has a GitHub Pages site of its own, so GitHub answers every address under `mollendorff.ai/forge` with a redirect to Forge Studio.
Forge's own documents link to that address, so the redirect is left alone.
A page in this repository must not take the name of a repository that has a Pages site: it would never be shown.

## What else was considered

- **Fonts from Google:** the site loads nothing from other sites.
- **The ship drawn by a script, as in the draft:** the site runs no scripts, so the drawing is written out in the page.

Signed: Claude, after Iris, messenger of the gods, site code session.
