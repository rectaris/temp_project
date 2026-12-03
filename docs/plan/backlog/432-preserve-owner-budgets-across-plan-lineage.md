# Preserve owner-selected finite budgets across execution lineage

status: backlog
primary_invariant: Every enrolled generalized execution preserves one owner-selected finite cumulative budget across plan lineage while retaining exact scope, owner provenance, terminal stops and unchanged quality/external gates.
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
  - {"evidence":"plan-execution-state.py already binds epochs, canonical parent-owned registries and terminal continuation leaves; new generalized mode can reuse those invariants without widening historical readers.","kind":"existing_mechanism"}
  - {"evidence":"The sandboxed runner already persists parent-known process results, attempt lineage and telemetry; task worktree publication verifies exact accepted commits and ownership.","kind":"existing_mechanism"}
  - {"evidence":"Canonical claim/journal and guarded private-path patterns exist in execution and worktree tooling; deterministic runner tests use offline synthetic worker processes.","kind":"existing_mechanism"}
  - {"evidence":"Existing network-disabled validation/preflight, parent-observed starts/time and canonical ledgers support deterministic offline fee-mode fixtures; no live contract, account or tariff is asserted ready.","kind":"existing_mechanism"}
completion_conditions:
  - Generalized mode has a new exact execution/policy schema with explicit finite totals and immutable enrollment; historical standing and ledger schemas retain their two/four-review limits.
  - Every plan, continuation, repair, successor, baseline and task transfer uses one canonical root delegation budget and cannot reset consumed or reserved amounts.
  - Budget claims are reserved under lock before effects, settled by parent-observed receipts, and retained on crash; deadline, execution, review and cost ceilings refuse before a new start.
  - Generalized parent remediation can continue beyond four reviews only within an explicitly enrolled finite total; stopping creates a linked child, never mutates a terminal predecessor.
  - Start, correction, review, validation, apply and publication verify the same policy generation, ownership and lineage; cancellation closes effects and prevents revoked results from publication.
  - Root/template inventory and safety policies match; absent enrollment preserves old behavior and the generalized mode grants no new external authority.
completion_witness_map:
  - {"condition_sha256":"sha256:2bd4a8bfc1c4d847a62ec0b113013fd57731b1b533848d5cacc75e41ba7929f7","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:883e15c821fdc645c53a56b432040ff9d86176d5ce5afabd85d397730218f8dc","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:2c4f8117e82fe59c7879bad1dcac5c52549053cb5262c2b67ffdcdf16bc433f7","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:edf991fc7a669aab1e8036f4e1277a8cca3f5d5b9e568ce60e3446ed3340770c","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:0fee834c6f8cbb241e6daf42ac3002ae6f1377c07fda9c18887a62a07d22ef0a","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f28f67536d9822e6a3ea635268ff198b3eae9b169030cd64bf5b922e7bad1eae","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - AGENTS.md
  - template/AGENTS.md.jinja
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - scripts/project_workflow/owner_delegation.py
  - template/.project-agent-workflow/scripts/owner_delegation.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-root-agent-policy.py
  - template/.project-agent-workflow/scripts/lint-plan-docs.py
  - scripts/check-copier-template.py
  - tests/test-plan-execution-state.py
  - tests/root-plan-lifecycle.sh
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - tests/test-sandboxed-plan-worker.py
  - tests/test-validation-tools.py
  - tests/validation_tools/worktrees.py
preservation_scope:
  - none
context_files:
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/plan/backlog/431-bind-expiring-owner-policy-to-standing-continuations.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Fresh owner enrollment binds repository, purpose, immutable requirements/safety, exact paths, permitted operations, ownership, expiry and explicit finite totals; prohibited dimensions use zero, permitted dimensions use positive bounds, and omitted or unsupported evidence refuses.
  - A synthetic enrolled run with review ceiling above four can repair and obtain a fresh fifth review; unenrolled and historical runs still refuse it, and total-ceiling exhaustion always stops.
  - All child genesi claim the same root budget; alternate plan IDs, state paths, registries, clones, transfers and repair starts retain actual prior spend and reject duplicate or orphan roots.
  - Operations require trustworthy worst-case reservations for cost and time; unknown accounting is not zero, pending work stays charged, and worker timeout/cancellation respects remaining limits.
  - No review, apply or publication bypasses exact-target preflight, independent receipt, fresh review, zero unresolved High/Medium, declared validation, scope or provider/host gates.
  - Concurrent claims cannot overspend; crash recovery only settles the exact claim, revocation denies later effects, and a missing or old policy cannot downgrade the binding.
  - Old schema readers, stopped bytes and project-owned settings remain unchanged; generated inventory and new optional module consumers are verified by parity and lifecycle fixtures.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ceb4cc7d48d4abf210742c603b745b670ada59bbd429285a87d81ce231191936","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:9360a5d9786b0fe46a8b8c1a608c8fe2ce84db2a6e13ccb0003cdd9519eae324","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:e986702e80f79741cb9548fdfa8da4f2d9efd7a907fb301fcb6a6fa186e3db57","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:8e684c893ec57c4b81cc39fb0da683db48298e4ae187e57f27b88e46a0d259c6","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:cc46977d4fbbd2ae4bdff88ca80add6249e98ec3c915ca7444e3d2c138b6f428","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:5dec11cf9e24bf8260ab382aa689abcab49ba7f72a96ec4846d0457b06d07be1","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:b093b7645e8892445d2cc94e75b82bf02a8fec09cbd936efe7fb7891ff904ef1","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - Unresolved runtime enrollment/effect gate: before any real generalized root enrollment or profile effect, verify the directly adopted owner configuration and exact supported bounded-cost profile. Disabled profiles and offline synthetic fixtures permit this feature development under installed controls; missing or unsupported live provenance/accounting refuses real enrollment/effects and is never inferred from backlog registration.
  - Admit only after the predecessor docs/plan/backlog/431-bind-expiring-owner-policy-to-standing-continuations.md is checked and its exact checked archive, accepted commit and verified budget/authorization schema are bound in coordinated authoring.
  - Run serially with an exclusive plan-bound task worktree; resolve Plan 429 shared index and policy/tooling changes before first product write.
  - Use installed parent-direct approval, review and validation controls for this implementation; the newly developed feature cannot authorize, enlarge or accept its own implementing task.
  - Keep this plan in backlog until predecessor docs/plan/backlog/431-bind-expiring-owner-policy-to-standing-continuations.md is checked. At activation resolve that exact plan id through docs/plan/checked.md and rebind its context and gate reference to the unique checked archive; never run merely because a slug or new session exists.
checked_summary_ja: 計画をまたいでowner選択の有限総予算を保持する。

## Decisions

- Add owner_delegation.py as an imported responsibility module for immutable enrollment, canonical root registry, budget claims and receipts; register both source/module counterparts in Copier inventory.
- Use a distinct generalized schema discriminator and explicit root enrollment, not an increased MAX_CUMULATIVE_REVIEWS constant or reinterpretation of old records. Historical standing mode stays unchanged.
- Enrollment requires parent-verified supported direct owner source, immutable exact instruction bytes and task evidence; existing old standing quote alone cannot prove new broad authority. If the runtime cannot establish direct owner provenance, require the owner in that task and refuse caller-authored role/signature claims.
- All limits are mandatory: UTC expiry, active execution milliseconds, action starts, actual model starts, formal reviews, strategy changes, successors, concurrency, and mode-specific monetary limits. Offline mode has explicit zero monetary/model starts and no tariff or currency requirement; additional-fee-free mode has monetary zero; metered mode uses finite integer minor units in one fixed currency. Prohibited dimensions use explicit zero, permitted dimensions positive finite bounds. No default values or unlimited sentinel.
- Canonical root identity is keyed by repository plus enrolled owner-purpose/requirement identity under account-owned external storage; use existing guarded private paths and atomic exclusive claims to reject another fresh root for unresolved logical work.
- Stop/restart and leaf migration preserve original state bytes and consume one immutable predecessor leaf. Generalized parent-direct remediation takes a new linked child only when remaining root budget and fresh target review permit it.
- Keep local isolated candidate limits at one generation and one correction; after rejection switch strategy rather than loop the same worker. Generalized parent correction allowance is a separate finite enrolled count, not a bypass of candidate isolation.
- Reserve all operation upper bounds before effect under the canonical root lock; settle from parent-observed process/review/validation receipts, never worker success claims. Persist pending reservations after crash and enforce exact same-claim recovery.
- Cost uses integer minor units and validated bounded rate/request/token evidence; no known maximum cost means no metered model/provider start. Offline fixtures inject trusted synthetic rates; unsupported live billing is an explicit blocker, never invented pricing.
- Bound process timeout and cancellation by remaining active time/deadline; persistent monotonic accounting is tied to the host/process incarnation, and ambiguous restart retains its reservation. No new model backend or installer.
- Slice two builds and tests successor/repair budget attachment primitives but does not authorize their real reconstruction/scope transitions until slice three adds required independent classification and requirement mapping.
- Legacy resolve-owner remains fresh human judgment only; generalized continuation never derives owner-accept or clears unresolved findings.
- Implement effect gates for root claim and generation at runner start/correct/validate/apply, review admission and existing task publication; stale result retention grants no later acceptance.
- Concurrency ceilings narrow existing admitted execution only; this series introduces no new parallel group/adapter authority. Serial remains the default and unsupported concurrency refuses.
- A verified prepaid/no-incremental-charge execution profile may reserve zero marginal cost only from supported configuration evidence; unknown billing never becomes zero. The owner monetary ceiling remains finite and explicit.
- The owner instructed: "提案の方針でプランを作成して開発を進めよ。" This approves planning and future development under the installed controls; it grants no concrete runtime budget, external model transmission exception or retrospective acceptance of stopped plan429.

## Tasks

- [ ] Inspect existing epoch, review-route, ledger/event limits, root registry and task ownership APIs; settle exact schema and lock hierarchy before coding.
- [ ] Implement immutable enrollment and one canonical append-only root budget with checked claims, reservation settlement, bounded journal capacity and fail-closed duplicate-root detection.
- [ ] Add explicit generalized execution admission and linked-child remediation retaining terminal predecessors and root spend; implement verified successor/repair attachment primitives.
- [ ] Integrate root reservation and revocation checks at supported runner/review/validation/apply/worktree publication effects, keeping raw findings outside the budget ledger.
- [ ] Add offline proofs for fifth eligible review, finite ceiling, no reset across lineage, unknown cost refusal, crash/race/cancel and root/template/no-enrollment behavior.
- [ ] Perform installed fresh independent review and focused witnesses, then unchanged authoritative validation, scoped commit and checked publication.

## Validation Notes

- Implementation authorization source: the user instruction quoted in delegation from source thread 01a0f22a-9feb-70df-bb3e-a64d900f302c: 提案の方針でプランを作成して開発を進めよ。 This is design/development approval, not a host execution approval or a runtime policy enrollment.
- Historical unnumbered preparation used HEAD 5d16630. This numbered backlog is authored from published cf5c1d7; registration does not enroll runtime policy, migrate ledgers or start models/APIs.
- Explicit finite runtime values are required but deliberately not adopted here; implementation approval is not enrollment or host execution approval.
- Assign predecessor_plans and inherited source references only using real published/checked paths during coordinated authoring; the current input schema does not support guessed predecessor fields.
- Authoring only: owner approved the proposed development direction. Source policy/tooling remains unchanged; runtime expiry, budget values, provenance and bounded-cost profiles are not adopted or proven by registering this backlog plan. No model starts, product implementation or live stopped-task enrollment occur here.
- Owner provenance and fee-mode design: directly received owner adoption is verified by the responsible parent and bound to exact committed configuration bytes. Git author, child quotation or role=user JSON alone cannot prove human origin; local checks prove integrity and bounded propagation, not human authentication. Disabled, unselected profiles permit backlog authoring but cannot enroll real execution.
- Distinguish enforced offline commands, existing-contract operations with verified absence of incremental charges, and metered calls whose complete worst-case charge can be reserved before transmission. Unknown account/contract routes, paid fallback, hidden retries or unbounded billable items refuse admission. Current accounts and tariffs remain unverified; synthetic fixtures confer no live authority.
- The profile design and 30 advisory cases are historical preparation inputs under /tmp/owner-admission-profiles.a320Wh; implementation must reconstruct durable offline witnesses within this exact write scope. No new settings-file route is admitted here. Offline receipts never replace fresh independent review or host approval.
