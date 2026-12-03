# Show source-bound dependents in the observed static import subgraph

status: checked
primary_invariant: The additive reverse-dependent view derives only from already captured declared-source observations, includes only other parsed sources reachable through recorded lexical edges, preserves unknowns and existing relations/cycles, and grants no execution, scope or acceptance authority.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Accepted487 already supplies parsed/unknown source-bound nodes and a completed lexical adjacency in _describe_relative_import_relations. Reverse traversal needs no source acquisition, new import resolution, runtime execution or authoring change.","kind":"existing_mechanism"}
  - {"evidence":"The shared actual CLI fixture _exercise_relative_import_cli already exercises root, fresh generation and real supported Copier updates with chains, duplicate paths, cycles, ambiguity, missing/unparseable sources and changed bytes.","kind":"existing_mechanism"}
completion_conditions:
  - The existing optional static-relative-import diagnostic emits sorted source-bound direct and inclusive-transitive OTHER dependents solely from captured relations; unknown targets retain null sets, cycles terminate without self membership, and changed source observations replace old results while preserving nonexecution and authority boundaries.
  - Actual root, fresh generated and supported Copier-updated CLI consumers expose the same source-bound reverse-dependent behavior while preserving ordinary checks, project-owned artifacts and unchanged validation.
completion_witness_map:
  - {"condition_sha256":"sha256:3d38261838a488a0fccffac9f9dd65f421cfcf6c8d905027d127c464d76e7622","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f0b93132513da22942b7eb819dbb10dee7d00d4562cedd6107907b08fed8f1d1","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - tests/validation_tools/plan_authoring.py
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_authoring.py
  - tests/copier-update.sh
  - docs/plan/checked/2026/10/16-31/487-observe-static-relative-import-relations.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - For every declared Python source, the existing optional graph shows direct and inclusive-transitive other observed importers with exact captured digests, unknown targets remain unknown, self/cycle/duplicate and changed-source cases are correct, and actual root/generated/updated consumers preserve nonexecution, unchanged ordinary checks, full validation and no new authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:4ffedba68ff1129754c615a307554e48f1bb5b8e6f1ff7f21fd9795acca9f751","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 観測済みの静的import関係から参照元の候補を示す

## Decisions

- Tier1 has exactly one indivisible acceptance item. Admit and implement serially only after Plan505 is accepted, archived and published; preserve all cumulative canonical history and source478 refusal without retry.
- Extend the existing optional graph with reverse_dependents; no new CLI flag, input, scanner, state store, policy gate, implicit scope or control adoption. Derive solely from the already complete indexed observations and lexical adjacency.
- Direct sets contain distinct OTHER parsed importers; transitive sets include direct and longer-path importers. Exclude the target even in self/mutual cycles; keep existing relation/cycle output unchanged. Unknown target sets are null, not empty.
- Use observed source digests without recomputing or reading files. Sorted endpoints are candidates for inspection in this supplied subgraph only, never complete runtime dependencies, required edits, permission or evidence of responsibility separation.
- Extend the existing shared root/installed CLI fixture for importer direction, diamond deduplication, unknown and changed-source cases. Retain existing full mandatory suites and exact-target independent review.
- Main owns implementation, review admission, validation, commit, lifecycle and managed local publication; Orca output remains read-only advisory and its finished tab stays closed.

## Tasks

- [x] Add the source-bound reverse-dependent view to the completed observed adjacency without source reads or changed resolution/SCC behavior.
- [x] Mirror the helper and specification, extend the existing actual root/installed CLI fixture for correct direction, cyclic/unknown/multiple-path and changed-source semantics, and update the changelog.
- [x] Exercise the actual CLI path, obtain genuine exact-target independent clearance, run every unchanged focused and authoritative command, commit and canonically accept the product.
- [x] Complete/archive the plan and publish locally with the task checkout and temporary branch absent; update only evidence-backed Issue subconditions and reassess the remaining direction.

## Validation Notes

- Owner requests Orca-supervised autonomous development, closing completed tabs and updating implementation and completion checkboxes only on actual evidence.
- Read-only Orca run run_ae4dab1f2777 recommended the six-path derivation; parent directly read the existing algorithm, fixture, specification and fresh Issue16. No actual responsibility split or runtime/whole-project completeness is claimed.
- Private unnumbered audit: issue-orca-development-20261028/reverse-dependent-decision-audit.txt. This candidate was prepared during Plan505; numbered authoring followed its committed acceptance, archive and managed local publication.
- Provisional authoring checks are retained separately from implementation execution. The first prepublication lint exited 1 because context named the nonexistent `scripts/plan_authoring.py`; the root entrypoint directly imports `project_workflow.plan_authoring`, so the draft now names its existing `scripts/project_workflow/plan_authoring.py`. No plan execution had been initialized.
- The next prepublication lint exited 1 at `tests/validation_tools/changes.py:237`: its disposable source overlay uses `git ls-files`, so it copied the modified tracked active index but omitted the newly authored, still-untracked plan. The authoring source must stage both its plan and index before this existing fixture can observe a coherent source. No product code, test or validation authority is changed for this preparation correction, and neither failed check is claimed successful.
- After supplying the coherent staged authoring source, both unchanged prepublication commands passed in the authoring checkout's locked environment; the authored plan was committed and locally published as `2ab6977bc4518f477ae9a041ffb24a650a600c56`, then its direct-task checkout/branch were removed before implementation. The two earlier failures remain distinct from this passing result. A reviewed local feedback draft retains the source-preparation omissions and unknown template attribution; no tracked feedback record or extra product framework was added.
- Product commit: `14f8cc1fc143b0345c2683d94d0f78052ac97a65`; canonical necessity-1 acceptance: `reverse506-accepted01` in external run `issue16-reverse-506-20261028`. Exact reviewed target: `sha256:309f4779e0254e92dc5ea7ed1de294e396073ee318ea199aea9d0de1e5e770ec`.
- Actual CLI before/after used four explicitly selected repository scripts. The new view lists `copier_fixture_validator.py`, `shell_execution.py` and `shell_functions.py` as direct and transitive other importers of `shell_lexical.py`, with exact captured digests. Their source bytes, the original nine relations and 26 unresolved entries, nodes, cycles and authority facts stayed unchanged. This is an observed lexical subgraph, not a runtime or complete impact proof.
- The shared actual root/generated/installed fixture covers chain direction, duplicate/diamond paths, an outsider into a mutual cycle, self exclusion, isolates, unavailable/unparseable null sets, ambiguous and undeclared targets, and changed source digests/results. Its selective diagnostic test passed; full declared consumer commands later passed separately.
- Genuine native route and exact-target review used the existing dispatch, collect, canonical registry and returned parent commands. Review `reverse506-review01` reported no findings; reviewer session `sha256:6f090f5771251ca437306bcb654b9dc590374440b90bb4008370dd8d10ff8698` was admitted once. No unobserved provider-side execution identity is inferred.
- Every declared focused command passed unchanged through this checkout's `uv run --locked`: `python3 tests/test-validation-tools.py`, `tests/copier-update.sh --require-copier`. Every authoritative command passed unchanged: `scripts/lint-project-workflow.sh`, `tests/smoke.sh`. Ordered actual exits and output digests were admitted in the external focused/authoritative receipts; total capture-process wall time was 2629.83 seconds, not human work or provider response time.
- All selected early checks also passed without replacing formal validation. The referent contract preserved direct/inclusive-transitive other sources, unknown target sets and unresolved runtime facts; its target definitions and semantic diff passed before advisory closure.
- Existing run-resource summary plus explicit original process captures bound two native reviews and two route probes across Plan505/506. Remaining path/evidence selection, source/preflight judgment, unsuitable optional-input refusal and authoring omissions are retained. Comparable human preparation, provider-only latency, total maintenance reduction and billed cost remain unobserved; no effectiveness checkbox is inferred from successful product acceptance.
- Managed archive/publication and evidence-backed Issue updates remain parent-owned closing actions. No runtime scanner, implicit source scope, prohibited dependency rule, source execution, permission expansion, remote push or whole-Issue16 completion is claimed.
