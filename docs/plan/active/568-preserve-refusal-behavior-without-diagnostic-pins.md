# Preserve resolver refusal and no-artifact checks without incidental diagnostic pins

status: in_progress
primary_invariant: Invalid resolver input remains rejected with the documented failure exit and without evaluation artifacts independently of incidental diagnostic phrasing; the separately stopped source requirements, safety and validation authority remain unchanged.
task_types:
  - planning_docs
  - harness_evaluation
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: low
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual Plan567 focused command python3 tests/test-agent-eval.py exited1 with177 tests/failures2 at assertIn. Output sha256:ba59441ab9b9f241fbca9fe2a4e5d0c5f992e4450966de8a0e29d1b01c3cbf93; canonical failure b72fa02d7b17862a87e8eb94fcd2f7cc6b90be3187f56e759538a3a6adebd388. No rerun; later commands unrun.","kind":"existing_mechanism"}
  - {"evidence":"Fresh actual native Medium receipt abd69ad5c0515c6a1a20062fba228094ec992e851b8e7dca698fe743fbe3b154 was formally admitted. Exact cause confirmed at50099c697670b2b7f4e313370e27a17938e97e25e752e2de7b8e32f4648e7d0b, then classified independent_repair_required. Source run remains stopped; this is no product clearance.","kind":"existing_mechanism"}
  - {"evidence":"Existing ResolverFixture.assert_refused invokes the real isolated resolve CLI, checks exit1/classified error, then artifact absence. The two fragment failures precede absence checks. Retain all version-only/network/model/writable-case inputs, remove only incidental diagnostic dependence, and execute actual refusal/no-artifact checks; no parser change.","kind":"existing_mechanism"}
  - {"evidence":"Complete15-path source patch retained as175664 bytes, SHA f1bc2456b2b1c4180d781cd8ca955b050290c1923008442bdcf5cf5e078defe7. Stopped-source repair_plan gate0. Scope tests/test-agent-eval.py plus CHANGELOG.md; authority remains root lint/smoke. Audit 1bf59d04fae4291bd10d23428423176af5ad4cad9cdb687bddaac97735cf2dcd.","kind":"existing_mechanism"}
completion_conditions:
  - Every existing isolated definition version-only mutation remains exercised and must be rejected with exit1 and no .agent-artifacts; schema2-on-legacy-fields is not misdescribed as proving schema2 itself unsupported, and no new diagnostic text is pinned.
  - Existing shared inline network, inexact model and writable-case mutations each remain exercised and must refuse with exit1 and no .agent-artifacts independently of incidental diagnostics; valid existing resolver behavior and original source isolation requirements remain intact.
completion_witness_map:
  - {"condition_sha256":"sha256:af095038722ef23c14eb6c71bbf365af77e259314874d794bca8d1f4d1ba08df","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:b7fd5670ed78e6ab4cc7950dd1f2ad4d9c394d31aaa2efdaaddbe96e292006f5","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - tests/test-agent-eval.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/567-apply-owned-run-resource-controls-and-observations.md
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/agent-eval.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Every existing version-only, shared-network, wildcard-model and writable-case mutation refuses with exit1 and no .agent-artifacts without incidental wording pins. Preserve Plan567 product requirements, parser/runtime and authority. Exact-target independent clearance, full focused suite and unchanged lint/smoke precede accepted commit, ordinary local publication and retirement.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ea4472761d30802d1084efd48289877d730357dda319248bac4d263aa01b66b8","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 不正入力の拒否を文言に依存せず検証する

## Decisions

- Tier1 low-risk/low-ambiguity serial parent_direct, exactly one acceptance and one refusal-test contract, exactly two product paths. This is a separately accepted prerequisite, not Issue44 resource delivery, final source review or source validation credit. Root-only tests/changelog have no installed template counterpart; no policy/tooling/runtime distribution is changed.
- Keep the real isolated CLI fixture and all invalid-input mutations. Remove incidental diagnostic pins from the two affected cases, rename any obsolete schema-only test description to its concrete version-only-input behavior, and retain exit1, classified graceful refusal and no-artifact checks. Do not restore/re-pin old/new error strings, suppress failures, delete meaningful scenarios or modify production parsing.
- Keep the stopped source567 run, original full candidate, actual failed capture, independent Medium, confirmed diagnosis/classification, canonical reviewer registry and all cumulative known/unknown history unchanged. Author/publish the exact deferred-source prerequisite metadata and this checked plan first; no reconstruction contract or new source requirement is authorized.
- Use the existing schema8 independent_repair relation and unchanged adopted control/policy in the separately bound implementation checkout. Obtain a genuine native route before product writes, fresh exact-target independent clearance and actual focused/lint/smoke proof. Requested profile/model is not observed identity; no alternative receipt, runtime/account/model/provider/payment change or log trimming.
- After actual accepted scoped repair commit, normal completion/archive/local dev publication and task retirement, reactivate original567 only through the installed checked-repair resumption path and a fresh execution. Re-prove all original567 requirements and its original3focused+2mandatory checks; do not reopen its stopped run, count this auxiliary fix as resource acceptance or infer artifact absence from the original failing calls. No code push or Issue checkbox/closure change from this repair alone.

## Tasks

- [ ] Publish this exact checked implementation repair plan with the original source deferred and naming this prerequisite, then retire the metadata-only authoring checkout before preparing the repair implementation task.
- [ ] Prepare the separate bound implementation checkout and real independent_repair lineage/registry/native route, then preserve every invalid-input case while removing only incidental diagnostic coupling from the two affected refusal tests; update CHANGELOG truthfully without production changes.
- [ ] Run the declared focused suite with actual exit/output captures and inspect real refusal/no-artifact behavior, obtain genuine final exact-target independent clearing review, and run both unchanged authoritative commands in the own locked environment; retain every failure and its existing diagnosis/classification gates.
- [ ] Commit only the exact accepted two-file repair and record real implementation_accepted, then complete/archive/local-publish/retire through existing parent-owned paths. Leave original567 fresh resumption, complete resource delivery and whole Issue44 reflection explicitly unfulfilled by this auxiliary repair.

## Validation Notes

- Original source failure, fresh Medium admission, confirmed diagnosis and independent classification are parent-owned retained evidence, not a synthetic receipt or permission to reopen the stopped source run. Source original f1 candidate and every original requirement/validation stay intact.
- The actual failed calls stopped at assertIn before no-artifact checks; artifact absence there is unproved. The fresh reviewer inspected source and selected bounded parent observations, not raw failed output or an independent runtime reproduction; keep those provenance limits explicit.
- Metadata-only authoring writes are provisional until ordinary validated local publication. Allocate this plan identifier under the shared lifecycle lock; do not hardcode a successor or use plan history as a budget reset.
- The canonical repair_validation declaration contains only the two admissible authoritative commands; the real full evaluation suite remains a separately declared focused command. This avoids a diagnostic selector being mistaken for validation authority.
