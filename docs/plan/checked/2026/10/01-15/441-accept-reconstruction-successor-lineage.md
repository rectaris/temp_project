# Accept reconstruction successor lineage through completion

status: checked
primary_invariant: The plan linter accepts exactly one supported lineage source shape: legacy replan_source or reconstruction-generated replan_sources.
task_types:
  - planning_docs
  - template_workflow
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"supportcard-status Plan 306 carries reconstruction-generated replan_sources, while the generated lint rejects it because it requires singular replan_source.","kind":"reproduced_defect"}
  - {"evidence":"restructure-plan.py validates schema-3 successors with plural replan_sources and existing generated lint already validates legacy singular replan_source.","kind":"existing_mechanism"}
completion_conditions:
  - Generated lint accepts a normalized legacy singular source or a nonempty normalized plural source, rejects both forms together, and does not treat primary_invariant alone as lineage.
  - A reconstruction-generated plural-source successor passes lint and reaches checked archival without manually changing its contract-bound lineage.
  - Root and generated policy document the mutually exclusive legacy and reconstruction source shapes without changing immutable contract bytes.
completion_witness_map:
  - {"condition_sha256":"sha256:838c89258e068e02b3d47f028aaf3574b633b050e4c3db5887eef30036299828","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:916d7a074163bb1e60facf255c29dfd804061faa6defe9f188250cc9427e4424","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:63fc7718a5078f0787b40f992dcad9fbbac2b719a51535bf3915e4f4c18c363b","witness":"scripts/lint-project-workflow.sh"}
write_scope:
  - template/.project-agent-workflow/scripts/lint-plan-docs.py
  - tests/validation_tools/plan.py
  - tests/test-plan-restructure.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
preservation_scope:
  - none
context_files:
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - docs/agent/SPEC_DECISION_AUDIT.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 tests/test-plan-restructure.py
  - scripts/lint-project-workflow.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Reconstruction successors using replan_sources pass the same generated lint invoked by completion and finalization, while malformed mixed or missing source lineage still fails closed.
  - The generated lifecycle completes and archives a reconstruction successor without rewriting immutable replan lineage.
  - Root and generated workflow validation suites pass with the documented lineage compatibility rule.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:54e48945985d2d9a56962687f2562f4e7d75ae02f84dc57a8c0e8d3d20f943fd","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:4642e5768fef6d123c9f4a8c76a2575ef767847e6e39bad117630155fad328fe","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:7bbf0d09fef4446105cc2773fd5521ad26e7ff4aa16062fa7d763cf2e21eafc6","authoritative_only_reason":"Only the generated-project smoke suite exercises the installed lifecycle scripts as a complete rendered project.","stage":"authoritative","witness":"tests/smoke.sh"}
checked_summary_ja: 再構成 successor の lineage を完了処理まで一貫して受理する。

## Decisions

- Keep immutable reconstruction contracts unchanged and fix the generated linter at the compatibility boundary.
- Accept exactly one source representation: singular replan_source for legacy lineage or plural replan_sources for coupled reconstruction lineage.
- Keep primary_invariant independent from lineage-presence detection.

## Tasks

- [x] Update generated lint and both workflow-policy documents.
- [x] Add direct shape regressions and a reconstruction-to-archive lifecycle regression.
- [x] Run focused and authoritative validation, then complete and publish the plan without pushing.

## Validation Notes

- Before implementation, supportcard-status Plan 306 failed generated manifest lint with: replan_source must identify a normalized active or replanned plan path.
- Governed run: `plan441-cloud-adoption-20261006`; inherited OMP provenance gaps and all pre-admission refusals remain in local evidence. Historical validation was not used as a current witness.
- Focused validation passed in this task worktree's activated `.venv`: `python3 tests/test-validation-tools.py` (505 tests), `python3 tests/test-plan-restructure.py` (250 tests), and `scripts/lint-project-workflow.sh`. Actual captures were recorded with `cloud-validation`.
- Fresh separate delegated-cloud formal review 1 reported no findings and was admitted through the installed capture, registry, target and preflight gates. Requested model/effort were `gpt-5.6-sol`/`high`; provider execution and native resource guarantees remain unknown.
- The unchanged authoritative suite ran exactly once for this accepted target: `scripts/lint-project-workflow.sh` and `tests/smoke.sh`, both exit 0, followed by actual `cloud-validation` recording. Completion and archive gates passed before lifecycle edits.
- The exact reviewed product patch was committed as `7fe3444133ab9ffc3f622cd62746bcbe29915855` and bound to an installed checked checkpoint before these plan-lifecycle changes.
- Local run manifest after publication: `.agent-logs/retired-tasks/441-accept-reconstruction-successor-lineage/plan441-cloud-adoption-20261006/manifest.json`. Full-turn transcript and hook sources remain explicitly missing.
