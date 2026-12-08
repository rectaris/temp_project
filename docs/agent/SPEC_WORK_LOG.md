# Work Log

This repository root is a template development repository.
This specification governs how the repository's own development work is recorded: an Issue before the work, a pull request during and after the work, and a completion record inside the repository when the work ends.

It is the prospective replacement for new numbered plans as the record of the repository's own development work.
The replacement takes effect for root development only when the root policy migration (stage 3 of the approved migration plan) amends `AGENTS.md` and `docs/agent/SPEC_PLAN_WORKFLOW.md` accordingly.
Until that migration, this specification does not override the numbered-plan requirements in `AGENTS.md` and `docs/agent/SPEC_PLAN_WORKFLOW.md`: where the two conflict, the existing plan workflow governs, and the Issue, pull request, and completion-record practices in this specification are trialled alongside the current requirements (stage 2).
It does not change the plan workflow that the template ships to generated projects, and it does not change the lifecycle of existing plan files.
Existing checked plans stay readable as the historical record, and an active plan whose acceptance procedure is already in progress keeps its existing procedure until that procedure ends.

## Purpose

The numbered plans existed to keep the complete development process log inside the repository.
This workflow keeps the same purpose with three carriers:

- an Issue records why the work exists and what must hold when it is done;
- a pull request records what was actually changed, how it was reviewed, and how it was validated;
- a completion record under `docs/work-log/` is the part that stays inside the repository, because Issue and pull request text, review comments, and CI logs live on the hosting service and are not part of a clone.

The completion record is canonical for a finished work item.
When a pull request body and a completion record disagree, the completion record governs, because it is versioned with the repository.

## The Issue Is The Entrance

- Create one Issue per work item before implementation starts, using `.github/ISSUE_TEMPLATE/work.md`.
- The Issue number is the work item's identifier.
- The Issue declares: purpose and background, acceptance conditions written so that each one can be judged met or unmet, work that is in scope and work that is explicitly out of scope, affected areas and risks, and links to related Issues, pull requests, and decision records.
- State lives in the Issue: open means in progress or waiting, closed means finished.
- When a work item stops, record the reason and the condition for resuming it as an Issue comment before stopping.
- When acceptance conditions or scope change, update the Issue first and record the change as a comment; only then change the implementation.

### Small-Work Exception

A change that satisfies every Tier 0 condition in `docs/agent/SPEC_PLAN_WORKFLOW.md` (one file, reversible, already covered by an existing validation command, no new external effect, unchanged security boundary) may proceed with a pull request only and no Issue.
In that case the pull request body states, in its task section, that no Issue was created and why the change qualifies for the exception.
Counting one exact mirrored pair as one Tier 0 file follows the same rule as in `docs/agent/SPEC_PLAN_WORKFLOW.md`.

## The Pull Request Is The Implementation Record

- Every pull request follows the existing seven-section pull request template and links its Issue (`Closes #<number>` for the pull request that finishes the work item, or a plain reference for a partial one).
- No section stays empty; a section that does not apply states `none` with the reason.
- One Issue may have several pull requests.
  The Issue closes only with the pull request that satisfies every acceptance condition.
- Review handling is unchanged: request review after creation and after each fix push, and ask for merge only after the review outcome the repository's existing rules require.

## The Completion Record

- One completion record per Issue, regardless of how many pull requests the work item had.
- Path: `docs/work-log/YYYY-MM/<issue-number>-<slug>.md`, where `YYYY-MM` is the month the work item finished.
- Start from `docs/work-log/TEMPLATE.md`.
  The record names the Issue and every pull request with links, the completion date, the result (`completed` or `cancelled`), any decision made during the work with its reason, a one-to-five-line summary of the change, the validation that was run with its commands and results plus a link to CI, the affected areas and how to revert, and any remaining work as links to follow-up Issues.
- The record is part of the work item's final pull request, so a merged pull request guarantees the record exists in the repository.
- Add one row for the record to `docs/work-log/index.md` in the same change.
- CI raw logs stay on the hosting service and are not preserved; the record therefore always carries the commands that were run and a summary of their results, not only a link.

### Cancelled Work

Work that ends without a merge (cancelled or withdrawn) still gets a completion record.
Submit the record alone in a small documentation pull request, state `cancelled` as the result, and record the reason.
No work item ends without a record.

## Division With CHANGELOG

- `CHANGELOG.md` is the user-facing history of product changes.
- `docs/work-log/` is the development process log.
- Do not write the same full text in both places; keep each entry short in its own carrier and link between them when both exist.

## What This Workflow Does Not Do

- It grants no implementation authority by itself; the owner's instruction for the work remains the authority, as before.
- It does not retire, rewrite, or renumber existing plan files, and it does not change the admission contract for plans that generated projects use.
- Repository settings on the hosting service, such as creating labels, are outside this specification and outside a repository change.
