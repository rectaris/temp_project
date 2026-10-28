# Import the research proposal with admission-before-mutation clarification

status: in_progress
primary_invariant: The root-only unadopted research proposal preserves its exact original content except the provenance clarification, which refuses insufficient evidence before formal admission without registry or ledger mutation; no governing control or external authority changes.
task_types:
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: low
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Retained source64739ab4eeeaac4dfa303a025a8ef8471db95e77 and the private minimal patch6fb05bfdda5b77ee5f76af5981969e7b7fcb0a3151139fc7d4e6d43471d89a7b give one exact clarification; isolated selected text-hygiene exited0, originals unchanged.","kind":"bounded_prototype"}
  - {"evidence":"Owner selected latest local dev9b7e25a baseline with existing adopted necessity-1 controls, independent review and full mandatory validation; PR24 public-head correspondence is explicitly deferred and no remote write is authorized.","kind":"existing_mechanism"}
completion_conditions:
  - The root-only document matches retained source bytes except the exact minimal provenance clarification, preserves proposal and safety boundaries, and the scoped changelog records only this local documentation change.
completion_witness_map:
  - {"condition_sha256":"sha256:9aac8cb7e25c845a3c97d84a1f8377ea4835cd43bcd5807ea387359e651b89ea","witness":"python3 -I -S -B .agent-artifacts/pr24-document-witness.py"}
write_scope:
  - docs/research/review-execution-and-evaluation-proposal.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - references/validation.md
  - scripts/check-text-hygiene.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
focused_validation:
  - python3 -I -S -B .agent-artifacts/pr24-document-witness.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The imported unadopted research proposal distinguishes refusing insufficient provenance before formal admission without registry or ledger mutation from stopping an admitted execution, with unrelated original content, current controls and history preserved, independent clearance and all mandatory checks passing; PR24 public correspondence remains deferred.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:621848e6351826aa957c0ea6bf09ad8ffd170b74efd114a748c25cdca667b74d","stage":"focused","witness":"python3 -I -S -B .agent-artifacts/pr24-document-witness.py"}
integration_gates:
  - Author and publish this plan in an exact direct-task worktree before implementation. Use the published active plan in its own exact managed task worktree.
  - The original PR24 source/request/candidate and stopped or accepted execution records remain immutable. Latest owner choice and feasibility evidence are privately retained under pr24-local-application-20261028.
checked_summary_ja: 未採用の調査文書を取り込み、出所不足をadmission前に拒否すると明記する

## Decisions

- Tier1: bounded root-only research document import and changelog; no policy, tooling, template or validation-authority change. Root research has no generated counterpart.
- Owner selected 最新ローカルdevで文書修正. Import only this document into dev9b7e25a; preserve its historical dated source facts and every unrelated original byte.
- Use only the parent-authored minimal clarification; preserve rejected candidate and all original intake/execution records. No additional actual-PR native candidate inference.
- Formal local acceptance uses already adopted necessity-1 and genuine independent native review. PR24 verify-acceptance/public-head correspondence is expressly deferred by the owner, not claimed satisfied.
- No push, PR update, merge, controller adoption, provider/account/model/configuration changes or payment. Parent owns validation, commits, canonical acceptance, archive and exact task retirement.

## Tasks

- [ ] Import the exact retained research document with only the approved admission-before-mutation clarification; preserve all unrelated bytes and historical facts.
- [ ] Exercise the actual imported file with the private exact-content consumer smoke, record the narrow change in changelog, and obtain genuine independent exact-target clearance.
- [ ] Run the focused witness and both unchanged mandatory suites in the task environment; commit and canonically accept only the reviewed local scope.
- [ ] Complete/archive and locally publish to dev, retiring the exact task worktree and branch. Do not claim PR24 correspondence or perform any remote write.

## Validation Notes

- Owner baseline choice: 最新ローカルdevで文書修正. PR24 public-head correspondence is deferred by that explicit choice. Original source policy absence and no-mutation diagnostic are retained privately, not bypassed.
- Private evidence: /home/rectaris/.local/state/project-agent-workflow/executions/pr24-local-application-20261028/. Unchanged unknown historical consumption and prior observations remain retained.
