# Bind expiring owner policy to existing standing continuations

status: backlog
primary_invariant: An opt-in expiring continuation policy narrows verified standing authority without fabricating owner provenance, reopening stopped runs, resetting budgets or weakening existing acceptance gates.
task_types:
  - planning_docs
  - template_workflow
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"plan-execution-state.py already verifies pre-review standing registration, its ledger digest, stopped ancestors, continuation registry and derived receipts.","kind":"existing_mechanism"}
  - {"evidence":"Private path, canonical digest, append-only registry, lock and one-child checks already govern existing continuation effects; compose them without changing historical schemas.","kind":"existing_mechanism"}
  - {"evidence":"check-copier-template.py and test-plan-execution-state.py already cover standing quotation, root/template parity and unchanged historical continuations.","kind":"existing_mechanism"}
completion_conditions:
  - Register an opt-in continuation policy only against a verified pre-review standing record, exact epoch-zero ledger, repository, parent identity, finite expiry and bounds.
  - Refuse expired, revoked, wrong-identity, aliased, replayed or budget-exhausted policy continuations before child or authorization effects and retain crash reservations.
  - Preserve canonical stopped ledgers, historical schemas, every existing continuation eligibility condition, cumulative four-review maximum and final review/validation gates.
  - Root and generated instructions and execution commands enforce identical opt-in continuation policy without granting external access, owner acceptance or reconstruction authority.
  - A valid opt-in policy permits an already eligible same-plan continuation without another owner prompt; missing opt-in preserves existing behavior and the implementing task cannot authorize itself.
completion_witness_map:
  - {"condition_sha256":"sha256:db57b92b3c115dcab65f898124ebc558a0cef2ed068e5453720e8668a19a5245","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:b34fb22988133a17202b056476a5a177897fe0c2658447d5e147691c572b00bd","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:72cf85fe6e88bcf4764e769e839b0191c57cea04cd369104265c645864fcbda7","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:0f264d5fa1da07fb9cee612d06307befdc829fd8df028a2e6dd458a49cef7a0b","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:e663b6a0db61ca6e66ec7c3ef64f2e17d0fbc34dd3bb2418330d9480f4fb6634","witness":"bash tests/root-plan-lifecycle.sh"}
write_scope:
  - AGENTS.md
  - template/AGENTS.md.jinja
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - scripts/check-root-agent-policy.py
  - template/.project-agent-workflow/scripts/lint-plan-docs.py
  - scripts/check-copier-template.py
  - tests/test-plan-execution-state.py
  - tests/root-plan-lifecycle.sh
preservation_scope:
  - none
context_files:
  - docs/plan/replanned/2026/10/01-15/436-integrate-fixed-authority-parent-managed-worktrees.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - scripts/project_workflow/worktree_guard.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
  - bash tests/root-plan-lifecycle.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Policy provenance is the supported existing pre-review standing registration and its original digest chain; unsupported signatures, caller-supplied owner identity and child-authored quotes grant no authority.
  - Explicit policy expiry, exact parent identity and finite action limits are mandatory; no policy defaults to disabled and no field grants arbitrary scope or replenishes reviews.
  - Derive, verify and continuation consumption recheck policy under lock; stale or revoked derived records cannot create a child, and concurrent claims consume one permit only.
  - Interrupted claims retain their exact policy generation, budget reservation and predecessor; exact idempotent recovery only, with no deletion, reset or implicit free retry.
  - No stopped ledger is reopened; legacy limits, unchanged plan/invariant, exact-target independent review, zero unresolved High/Medium, focused and authoritative validation stay binding.
  - Root/template parity and root/generated policy checks fail on divergence; disabled and no-policy paths retain the previous lifecycle behavior.
  - Offline lifecycle fixtures demonstrate valid opt-in continuation and refusals before effects; this slice rejects adoption of already stopped or reviewed runs and excludes Plan 429 migration.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:1c3c3bcd1ef4626236f9837bc6ea9bdcb9d66d391a14e53046ca7ab685fd3138","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:55ef8b82f58e340d67e6beba0ceee3bb476b110c688b6dd465ac7a4f699ca586","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:86be312dc68358e004d8cf32a57e3e0971d962d4e977496a2ded45dc1e507ff7","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:9d1cc00ccbd00b424395977dcffe6e8a54ec8c2ca93b842305486e5bd0d02255","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:54aa98a1ff438d4222529df7a49c82c7cedf504209be7b9272306798e02eb6de","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:6078a433f5f15e66e5bbe8015197f5fcc5b18388b25943b7386aa9da88b5503b","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:d82ebce0594745c079daf58e7ec260316615c239c3c677dddac61060476f6072","stage":"focused","witness":"bash tests/root-plan-lifecycle.sh"}
integration_gates:
  - Plan430 reconstruction was published at cf5c1d7b590a86b05bd7238c7eed00e28857d0ca and its stopped source is replaced by the fixed-authority/snapshot series. Keep this plan in backlog until docs/plan/active/436-integrate-fixed-authority-parent-managed-worktrees.md is checked and published. At activation resolve its unique checked archive and accepted commit, reconcile the accepted authority/snapshot APIs, and preserve the 431 then 432 then 433 order; checked prerequisites 434 or 435 alone do not authorize this plan.
  - Promote and implement only in an exclusive bound task worktree with a fresh parent-direct epoch-zero ledger and a verified independent review route before the first product write.
  - Do not use this newly implemented policy to admit, continue, accept or publish this implementing task; follow the previously installed approval and execution controls.
  - This slice is foundation only; full owner-authorized functionality is accepted only by the final series slice after cross-plan budgets and governed scope/strategy/migration routes are implemented.
checked_summary_ja: 既存の事前承認継続に期限と有限予算を束縛する。

## Decisions

- Use one opt-in external parent-owned mode-0600 policy record, not a global enabled configuration; absence keeps existing behavior and creates no new authority.
- Registration requires the exact active unreviewed epoch-zero run and its verified already registered standing authorization; reject legacy, grouped, reviewed, stopped and post-hoc adoption.
- Store bounded project/repository and verified parent task-worktree ownership identity, standing/ledger/registry digests, purpose and immutable scope digest, explicit UTC expiry and finite continuation action limit. No arbitrary path expansion.
- Expose parent register, inspect, revoke and check operations through plan-execution-state.py; verify exact records and recheck under the canonical policy/continuation locks before any continuation effect.
- Policy registration narrows existing authority only. Preserve standing authorization and derived receipt schemas; bind policy checks in a separate private receipt with exact child identity, policy generation and reserved action claim.
- At registration bind the policy identity into one append-only epoch-zero event before the first review; receipt and event cross-references prevent omission or replacement of the policy on later derive/verify/continue paths.
- Explicit action limit is an integer from one through three existing continuation edges; actual review capacity is always recomputed from old eligibility and never exceeds four. No automatic value is adopted.
- Refuse unknown provenance instead of trusting a signature-shaped field. Existing standing record proves supported-entrypoint provenance only, not independent real-world owner authentication or host execution approval.
- New worker/model starts, monetary budgets, general repair/descope/restructure delegation, arbitrary scope changes, owner-accept, external operations and old stopped-run migrations remain outside this slice.
- Retain consumed policy claims after ambiguous crash and permit only the existing route-specific exact recovery; derive/verify alone never spends a new review or grants a child effect.
- Derive parent task/worktree/owner lease identity using existing worktree_guard.find_binding/verify_binding, never a display name or unverified session argument; make no stronger claim of real-person or real-agent authentication.
- Use one canonical policy path bound into epoch zero; hold its lock outside existing ledger/continuation lock sequences on all policy-bound effects. Revocation uses that same lock; schema and effect readers reject missing policy instead of falling back.
- The one-through-three action range and four-review maximum belong only to historical standing mode; the separately admitted generalized mode uses explicit finite owner-selected totals, never these historical constants as its total ceiling.
- Reserve the policy schema discriminator for historical-standing mode; generalized mode will have a separate exact schema and explicit owner enrollment, not reinterpretation of this record.
- The owner instructed: "提案の方針でプランを作成して開発を進めよ。" This approves planning and future development under the installed controls; it grants no concrete runtime budget, external model transmission exception or retrospective acceptance of stopped plan429.

## Tasks

- [ ] Reconfirm current published baseline after Plan 429 coordination; read immutable predecessor and policy sources and run decision-audit reuse preflight before editing.
- [ ] Add a bounded exact-shape policy schema and canonical private record readers/writers using existing symlink, link-count, permission, digest, locking and append-only helpers.
- [ ] Implement explicit registration from the already verified pre-review standing record; record provenance/binding once and refuse every unsupported input before effects.
- [ ] Implement inspect/check and parent-only revocation with an append-only generation change; bind reservations and exact child identities and define lock order to prevent double consumption.
- [ ] Guard policy-bound derive, verify and all eligible existing continuation consumption paths; preserve no-policy behavior and all stopped ancestor bytes and route-specific recovery semantics.
- [ ] Add the offline cases listed in the handoff and mirrored policy clauses plus deterministic parity and root/generated policy checks.
- [ ] Perform parent-owned exact-target preflight and fresh independent review, clear High/Medium findings, run focused validation then the unchanged authoritative suite, commit and publish by existing controls.

## Validation Notes

- Implementation authorization source: the user instruction quoted in delegation from source thread 01a0f22a-9feb-70df-bb3e-a64d900f302c: 提案の方針でプランを作成して開発を進めよ。 This is design/development approval, not a host execution approval or a runtime policy enrollment.
- No standing_continuation_authorization is auto-authored for this plan; parent must independently establish any execution continuation authorization using supported evidence.
- This unnumbered input is prepared at source HEAD 5d16630 without reservation, index edits, repository effects or implementation start; parent must recheck its exact bytes after shared authoring coordination.
- Normal runtime expiry and action limits are deliberately unset. Operators must explicitly select finite values; the range one through three comes from the three existing continuation edges, not a new review budget.
- This groundwork does not remove the four-review stop or delegate reconstruction. Those changes require separately admitted follow-up slices with cumulative budget enforcement and fresh owner policy enrollment.
- Series order: this foundation, preserve-owner-budgets-across-plan-lineage, implement-delegated-replanning-and-stopped-admission. Assign real plan IDs and exact checked predecessor paths only in coordinated authoring.
- Authoring only: owner approved the proposed development direction. Source policy/tooling remains unchanged; runtime expiry, budget values, provenance and bounded-cost profiles are not adopted or proven by registering this backlog plan. No model starts, product implementation or live stopped-task enrollment occur here.
