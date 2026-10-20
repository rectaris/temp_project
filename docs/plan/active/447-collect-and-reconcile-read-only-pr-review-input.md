# Collect and reconcile read-only PR review input without execution authority

status: in_progress
primary_invariant: Advisory PR review collection and sourced classification never grant code execution, GitHub write, acceptance, review clearance, budget or controller adoption authority.
task_types:
  - planning_docs
  - template_workflow
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing root/generated external-service checker admits task-scoped GitHub ordinary reads; gh REST reads expose all three review input types. The established root/flat module adapter and Copier inventory can distribute one advisory CLI without changing execution gates.","kind":"existing_mechanism"}
  - {"evidence":"Python standard-library flock, bounded JSON, atomic replace and subprocess support provide durable explicit local artifacts. Existing lint/smoke preserve full checks; focused isolated fixtures can exercise edited inputs, head changes, stale decisions and concurrent writers.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit same-repository PR collection reads GitHub PR, inline comments, whole reviews and conversation pages with current per-call authorization and refuses a head or PR-state change during acquisition.
  - Reconciliation preserves existing versions and decisions, deduplicates repeated snapshots, reopens classification on edited source or new head, distinguishes absent/self/bot-excluded items, and grants no execution or acceptance authority.
  - An exact-revision/head advisory judgment requires a concrete reason and evidence references; stale decisions, wrong PR state, contradictory input and unsafe local state writes refuse without replacing existing state.
  - Root and generated workflows provide the same collect, reconcile, classify and report behavior, with registered consumer-visible regressions and unchanged mandatory validation.
completion_witness_map:
  - {"condition_sha256":"sha256:a7c8f2be5f00c15b3659895a8d58846f75fc751a75682d18ae2dce694205b4b9","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:ef940b3f1b6e7cfa5bc814ce1867ac6e74d5b8b53cdd380d2b2b0edefcc8d5d3","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:2978c71101c8490c00fe1ed91900ad5548f64009ee3106d6dee2e7a022e3e2f3","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:03a0b33aca01d855a6d9a5e03e7c1a4e4f2a12e2d812c927619723694e4f1087","witness":"python3 tests/test-validation-tools.py"}
write_scope:
  - scripts/pr-review-intake.py
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr-review-intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/test-validation-tools.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - tests/smoke.sh
preservation_scope:
  - none
context_files:
  - references/orchestration.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
focused_validation:
  - python3 tests/test-validation-tools.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - For one explicitly selected same-repository PR, collect all review input types, preserve and deduplicate source/head versions, accept only sourced exact-current advisory classifications and report pending/excluded/inactive states identically in root/generated layout without any execution, publication, lifecycle, budget or acceptance effect.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:29ba4b1a7feca718db41c095c6eacdb2338ea03a917343f881bf729dc797878d","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
integration_gates:
  - Publish this authored active plan before implementation, then prepare its distinct bound worktree. Do not resume or modify old stopped execution ledgers, Plan387, old PR1 candidates, review25 or expired migration allowances.
  - Use bounded parent implementation for this inseparable CLI/module/test/distribution slice; candidate workers may not change validation or inventory inputs. Independent read-only review of the exact new feature remains mandatory.
  - This Tier1 advisory component owns no execution/continuation controller gate. Helper review is not claimed as a formal native receipt, turn-zero attestation or clearing of any old target. No evidence-mode exception is granted to other plans.
  - Only task-scoped GitHub ordinary reads are exercised. No model inference, credentials/configuration creation, Actions installation, automatic fix, push, reply, PR publication, merge, release or adoption is admitted.
checked_summary_ja: PRレビュー指摘を読取り取得し、編集と対象変更を保持して判定する。

## Decisions

- Reuse the installed external-service checker and existing root/flat-module import pattern; keep no second canonical policy or authority ledger.
- Store only allowlisted comment metadata, original body digest and source URL in private advisory artifacts, not raw comment text, PR body or source diff. Comment content remains untrusted data at acquisition; never execute it.
- Manual sourced judgments remain visibly advisory; new/edited/head-changed inputs stay unclassified until a real analyst supplies exact-target evidence. No fake model fallback or automatic keyword validity classifier.
- Treat closed/merged PRs and external forks as inactive or refused. Exclude self comments and bots outside the explicit allowlist without erasing retained history.
- Retain original Issue18 and model-comparison requirements and blockers outside this independent feature. An old expired controller allowance is not reused.

## Tasks

- [ ] Implement bounded GitHub read acquisition and exact-head reconciliation, with durable private advisory state and sourced classifications.
- [ ] Add behavioral regressions for real consumer failure modes and root/generated parity; register the new tooling with existing distribution and full validation.
- [ ] Exercise the actual CLI on an authorized GitHub read and synthetic changed-head/edit/decision paths, obtain independent review and run unchanged full lint/smoke.
- [ ] Update user documentation/changelog, record exact exercised evidence, commit, complete/archive and formally publish only the accepted local scope.

## Validation Notes

- Owner instruction in the current conversation: 提案の開発順序で開発作業をせよ。 このまま就寝するので、作業できる部分は自律的に作業を続け、こちらが行うべきことについては最後にまとめておくこと。 Original message identity is not observed; this quotation is not a native receipt or migration bootstrap.
- Source local dev a3cc820770056396a4d7b6283f6a7719e0e7bf5c is 85 commits ahead of origin/dev. Scoped local publication never implies those earlier commits are remotely accepted or available downstream.
- Plan448 is deferred only to serialize the owner-approved independent functional sequence. Its scope, acceptance, historical evidence, original deadline and consumption remain unchanged.
- Decision audit and all local run evidence are kept under .agent-artifacts/autonomous-development-20261013/. No test, model invocation or final acceptance is claimed by authoring.
- Source lifecycle alignment only: the preserved 447 checkout already records this deferred hold. The owner-approved independent review-trace feature is not a successor, repair, acceptance or continuation of 447. Preserve that checkout, its complete staged candidate, findings, source evidence and consumed budgets unchanged.
- On 2026-10-21 the owner instructed: 「提案の方針で開発を進める。」 The attached directive explicitly requires preserving this Plan447 candidate, findings and stop history and completing its read-only scope through normal admission. This activation changes no requirement, acceptance, scope, Tier, validation or external authority. The four reproduced Medium findings and the earlier missing-remediation-admission hold remain unresolved evidence; activation is not their clearance.
- Before any product correction, establish the first supported parent-direct admission under adopted necessity-1 and the existing canonical reviewer registry, then prove the actual independent route. The preserved 2026-10-13 artifact explicitly records that no execution ledger was initialized for447; do not manufacture historical receipts or zero advisory consumption. Keep the original two advisory sessions and all four counterexamples visible.
- Retain the exact pre-adaptation staged candidate and originals before adopting current published source in the same managed447checkout. Reconcile the existing candidate against that source through ordinary Git without dropping files, findings or history; any actual custody, source, operation or provider refusal stops its affected operation. No new Plan, replacement ledger, controller adoption or external publication is authorized by this activation.
