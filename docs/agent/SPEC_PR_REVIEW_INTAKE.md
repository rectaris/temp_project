# Advisory PR Review Intake

## Scope

`pr-review-intake.py` collects one explicitly selected same-repository GitHub PR, reconciles its review inputs, records sourced analyst decisions, and reports the latest retained observation.
It does not select the newest PR, install an Actions workflow, call a model, execute PR code, repair code, push, reply, merge, or grant execution or acceptance authority.
This is the operator-invoked read-only portion of review automation, not completed autonomous review handling.
The external-service policy remains the authority for every provider call; this artifact is not a second policy, budget ledger, review receipt, or owner approval.

The template-development repository uses `scripts/pr-review-intake.py`.
Generated projects use `.project-agent-workflow/scripts/pr-review-intake.py`.
The command and implementation are identical in both layouts; the installed command resolves its own managed module and external-service checker.

## Acquisition

`collect` requires an exact GitHub owner/repository and positive PR number.
The parent must establish authentication through the exact GitHub CLI/account/credential/command context and authorization for the complete intended reads before supplying `--provider-configured --task-authorized`.
Those flags assert previously established facts; they do not authenticate, authorize, create credentials, or override a refusal.
Each explicit GET, including identity, diff and pagination reads, passes the installed checker immediately before the GitHub call.
The hostname is fixed to GitHub and no arbitrary HTTP method, endpoint, shell command, retry or alternate provider is exposed.

Collection reads repository and PR identity, exact head/base, diff, inline comments, whole reviews, PR conversation comments, and check-run/status records for that head.
It re-observes the PR after acquisition and refuses a changed identity, state, update time, head or base without replacing retained state.
External-fork and unavailable-head repositories refuse; closed/merged PRs may be observed but cannot receive current classifications.
GitHub's separate endpoints are not an atomic transaction, so this check does not prove a simultaneous snapshot of every comment and CI event.
An edited or newly posted input is reconciled on the next collection; an incomplete/erroring/oversized fetch is never recorded as an empty successful stream.
Whole-review inputs must declare a known REST review state (`APPROVED`, `CHANGES_REQUESTED`, `COMMENTED`, `DISMISSED` or `PENDING`); missing or unsupported states refuse in both new observations and retained history.

Each subprocess is limited to 30 seconds and 2 MiB of output; each stream to 32 pages of 100 records.
State is limited to 8 MiB, 10,000 retained source versions and 64 decisions per version.
These are implementation bounds for this local reader, not owner spending limits or new controller authority.
Reaching a bound refuses rather than dropping history or inferring completion.

## Retention And Decisions

Identity includes repository ID, PR ID and source kind plus numeric input ID.
The same numeric ID or body in different source kinds does not identify the same input.
A source revision binds body digest, author, source update time, URL and original comment/review context.
Multiline context includes `start_line`, `original_start_line` and `start_side`; changing a range start or side invalidates its classification like changing its end.
A target digest binds repository/PR, exact head/base and diff digest.
Edits, changed original location, or changed code target require a fresh advisory classification; old decisions remain in the original version history.
Disappeared inputs remain explicitly absent, not processed or deleted.
Missing source time stays `null`; pending unpublished whole reviews remain excluded until submitted.

Persist only allowlisted metadata and body/diff digests, never raw comment/PR bodies or source diff.
The existing evidence-text credential detector checks persisted text fields; its pattern refusal is a floor, not proof that every possible private value is recognizable.
Argument parsing also uses fixed diagnostics rather than echoing invalid or unrecognized caller values.
Self-authored inputs, missing authors, empty review text and bots outside an explicit allowlist remain visibly excluded.
Allowing a bot as advisory input grants it no execution or policy authority.

New current inputs remain `unclassified`.
`classify` requires the exact item revision, head and target digest, an assessor, a concrete reason and at least one evidence reference.
Its four judgments are `valid`, `partly_valid`, `unsubstantiated`, and `specification_decision`.
A missing reproduction alone is not sufficient evidence that a finding is wrong.
A specification decision remains an owner question; recording it does not resolve the requirement.
Identical repeated decisions do not create another history entry; a changed decision is appended, never substituted for the old one.
Assessor and provenance values are analyst declarations, not authenticated runtime identity or formal quality clearance.

`report` shows current source applicability, exclusion/absence/inactive states, the latest advisory decision and exact-head CI observations.
It evaluates no required-CI gate, review gate, completion condition, execution permission or budget.
Every report declares `advisory_only: true` and `grants_authority: false`.
An empty pending list, GitHub APPROVED review, CI success or successful collection is not product acceptance or repair permission.
A decision is current only against the latest coherent retained observation; future repair/publication must fetch and verify GitHub again.

## Local Storage

Supply an existing owner-private state directory, with mode 0700 and no symlinked ancestor.
State and its persistent separate lock must be owned, single-link, mode-0600 regular files.
One exclusive lock covers acquisition, read/modify/report serialization and replacement, so an older paused collector cannot overwrite a later collection.
Waiting callers retain the existing bounded lock wait and may refuse while a collection is busy; this is not a durable queue or guaranteed eventual acquisition.
The complete bounded report must serialize before state replacement; same-directory temporary bytes and the directory are fsynced around atomic replacement.
Corrupt, contradictory, unsafe, other-repository/PR or unrenderable state refuses without replacing the previous observation.
The lock is retained, not deleted while other clients may depend on it.
This protects cooperative local callers under the existing same-account trust model; it does not authenticate caller-authored JSON or defend against arbitrary same-user replacement of the process and all its inputs.
Keep state in ignored local artifacts, never template payload, plans or committed approval records.

## Commands

For a generated project, set `INTAKE=.project-agent-workflow/scripts/pr-review-intake.py`; for the template-development repository, use `INTAKE=scripts/pr-review-intake.py`.
After the exact parent-owned provider preflight and read authorization:

```sh
mkdir -p .agent-artifacts/pr-reviews
chmod 700 .agent-artifacts/pr-reviews
python3 "$INTAKE" collect --repository example/project --pr 7 \
  --state .agent-artifacts/pr-reviews/pr7.json \
  --provider-configured --task-authorized
python3 "$INTAKE" report --state .agent-artifacts/pr-reviews/pr7.json
```

Take `REVISION`, `HEAD`, `TARGET`, `SOURCE_URL` and the selected item from that report, inspect the actual source and code, and record the analyst's real reason/evidence rather than copying a judgment blindly:

```sh
python3 "$INTAKE" classify --state .agent-artifacts/pr-reviews/pr7.json \
  --item review_comment:7 --revision "$REVISION" --head "$HEAD" \
  --target-digest "$TARGET" --judgment specification_decision \
  --reason "The requested behavior needs a specification decision." \
  --evidence "$SOURCE_URL" --assessor "$ASSESSOR"
```

`reconcile --snapshot FILE --state FILE` accepts explicit offline input without any provider call and labels it `supplied_snapshot`.
The input has exactly `repository`, `pull_request`, `review_comments`, `reviews`, `conversation_comments`, `diff`, `ci`, `self_login`, `allowed_bots` and `observed_at`.
The first five fields use the corresponding GitHub REST object/list shapes; `diff` is the original UTF-8 diff.
`ci` has `head_sha`, `checks` and `statuses`, using check-run and commit-status rows for that exact head.
Neither offline input nor a `github_get` collector provenance label authenticates an acquisition or supplies a formal receipt.

Scheduled acquisition, debouncing, evidence-backed automated judgment, single remote-writer ownership, sandboxed repair, trusted publication, latest-required-CI closure and external-effect crash reconciliation remain separate required integration work.
Before operating those paths, fix the deployment target, permitted authors/bots, write scope, mandatory checks, model/data-use suitability, finite operating allowance, authentication and durable Actions storage with the owner.
Do not enable them by changing this advisory artifact or copying another project's permissions.
