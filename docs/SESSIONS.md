# Working on the site in a session

How an agent's session works on the site: where it starts, how a pull request lands, and what it leaves the next session.
The rules are in [AGENTS.md](../AGENTS.md).
A lesson that holds for every session goes here, in the pull request of the session that learned it, and not in a handoff.

## Starting

1. Read `AGENTS.md`, this page, `.asimov/project.yaml` and `.asimov/roadmap.yaml`.
2. If the owner gave you a handoff, read it: it carries only what is not on `main`.
3. Start your branch from the newest `main`: `git fetch origin main && git checkout -B <your branch> origin/main`, then push it the first time with `git push -u origin <your branch>`.
4. Read `git log origin/main --oneline -15` and the open pull requests before you start, so you do not redo work in flight.
5. Run `bash scripts/check-claims.sh` on `main` before you change anything, so you know whether it is red before you touch it.

## Pull requests

- Open a pull request when the work is ready, as ready for review, not a draft.
- A crew pull request lands under the standing orders in [AGENTS.md](../AGENTS.md), with merge method Merge, never squash, and with no yes from the owner.
- The check is `claims`.
  A completed check suite is not a green one: read each check run's conclusion.
- If `main` is red, the pull request that fixes it lands first.
  A branch cut from a red `main` fails the same check until it has the fix: merge the new `main` into it, push, and wait for `claims`.
- For stacked pull requests, land them in order: once one merges, merge the new `main` into the next, push, wait for `claims`.
- Bring `main` in with a merge (`git fetch origin main && git merge origin/main`), never a rebase, and never force-push a branch that has been reviewed.
- Before pushing to a pull request's branch, check that it is still open: once it has merged, the work goes on a new branch from `main`.
- GitHub Pages publishes `main` by itself a minute or two after a merge; check the live page when the change is one the reader can see.

## Handing off

- **A session clears at about 200,000 tokens of context, and never later than 300,000.**
  Every step reads the whole context again, so a step costs more as the context grows, and sharply past 300,000.
- At that point the session finishes the item it is on, writes its handoff as its last message, and stops, so the owner can clear it and give the handoff to a fresh session.
- The handoff carries only what is not on `main`: the branch, the open pull requests and their checks, work half done, and what was found but not yet written down.
  What is next is the roadmap; how to work is this page.
- Handoffs are saved outside the repository, where the owner keeps them; never commit one.
