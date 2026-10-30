# Reject duplicate explicit input files in the shared harness comparison CLI

status: in_progress
primary_invariant: One shared advisory comparison invocation rejects ambiguous repeated protocol flags and repeated physical explicit input files before stdout, including aliases/cross-role reuse; distinct same-byte files, valid ordinary/paired output, all bounds, coverage and existing decision authority remain unchanged. No transactional input snapshot or new control permission is claimed.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual unchanged root and shipped-source comparison CLIs returned0 for the same explicit evidence file supplied twice and the same ordering-attestation file supplied twice. The governing evaluation specification line11 requires duplicated inputs to refuse. Observation sha256:4db26af3c89ec53dc09ee9d3d370ec2bab58e4a9562dccf1e6c25ebe6f24bc3b retains explicit synthetic input and actual output.","kind":"reproduced_defect"}
  - {"evidence":"Additional actual root calls returned0 for a repeated --protocol flag, a dot-path evidence alias and an actual hard-link alias. Observation sha256:fc60d1426aa0f9c31aa609d58a2a3c6dde3161c923b5e7530778c35b22cfbca0. Owned temporary data was removed; no provider call or product change occurred during reproduction.","kind":"reproduced_defect"}
  - {"evidence":"Root wrapper delegates to the one installed comparator; the existing bounded reader already uses os/stat and64-file,8MiB/input,256KiB/output limits. Existing comparison fixtures launch actual CLIs, and the existing Copier harness exercises fresh and all supported update consumers. Evaluator arguments use distinct per-run files; profile recomputes through the actual shared CLI.","kind":"existing_mechanism"}
completion_conditions:
  - The shared CLI refuses repeated protocol options and duplicate physical explicit files, including aliases and cross-role reuse, before stdout; distinct same-byte files and valid ordinary/paired outputs retain their existing behavior and all bounds.
  - The unchanged profile consumer still recomputes and binds the ordinary comparison output without weakening declared source, evidence or adoption conditions; no historical experiment or accepted report is rewritten.
completion_witness_map:
  - {"condition_sha256":"sha256:871b1d808e010369d86bb61b14b2d3bbcf07dcc0a9e8563a6e5fbf80f313e020","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:8956545fa012e30010ac3837ef1af1ffde627fbd06abb7ac2c57a3c3bf0aaa9e","witness":"python3 tests/test-harness-profiles.py"}
write_scope:
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/compare-harness-runs.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_verification.py
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/plan/checked/2026/10/16-31/516-cover-managed-checked-repair-history-restoration.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_HARNESS_PROFILES.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-harness-comparison.py
  - python3 tests/test-harness-profiles.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Shared comparison CLI rejects repeated protocol flags and duplicate explicit physical inputs before stdout, including aliases and cross-role reuse, while distinct same-byte files and valid report bytes/decisions remain unchanged. Existing tests and real fresh/update consumers prove the boundary; exact-target independent review and original focused/full validation pass.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0e3bc38e7c541910fe83ea1197bbd786e338059c3646bb06beff8745fc0cac41","stage":"focused","witness":"python3 tests/test-harness-comparison.py"}
checked_summary_ja: 比較CLIで同じ入力ファイルの重複指定を拒否する

## Decisions

- One Tier1 indivisible acceptance, serial parent-direct and exactly four existing product paths. Accepted516 is checked, locally published and retired. Preserve adopted necessity-1 Git7501/B2, canonical registry, known/unknown consumption, eight retained obligations and non-runnable478. No writable worker or control adoption.
- Keep the single template comparator as the implementation and the existing root wrapper unchanged. Add no alternate engine, source loader, module, inventory or schema. Existing installed delivery registrations already include the selected files.
- Reject more than one --protocol occurrence instead of argparse silently keeping the last. Keep the valid returned Namespace.protocol scalar, existing required/choice semantics and the64-file/at-least-one-observation gates.
- Use one small bounded per-invocation explicit-file identity check with existing os/stat before report construction; refuse repeated paths, aliases, hard links and cross-role physical reuse. Do not deduplicate content hashes: distinct files with equal bytes and shared digest bindings remain legitimate. Retain the existing descriptor-based nonfollowing regular-file/content reader and limits.
- The identity preflight is not a transactional multi-file snapshot or guarantee against concurrent mutation/namespace replacement; grant no new effect or authorization. Do not introduce global/context-local reader state, descriptor/content caches or public parser-API injection solely to implement this local explicit-list contract. If a stronger boundary is shown necessary, retain the finding and stop before out-of-scope writes.
- Add focused behavioral regression to the existing consumer tests with actual file paths and real CLI. Assert refusal before stdout and valid same-byte-file behavior, not diagnostic wording, source text, forwarding or mocks. Keep actual same-input before/after output captures separate from permanent tests.
- Extend the existing actual Copier fresh/update installed-consumer harness. A copied-script generated-layout result alone is not delivery proof. Retain every supported lane, project-owned preservation behavior and mandatory validator; no live downstream update.
- Ordinary JSON/text and paired elapsed descriptions for valid identical inputs must keep existing bytes, coverage, failures/censoring and decisions. Existing profile recomputation and evaluator CLI arguments stay unchanged; historical frozen experiment digests are not rewritten to hide comparator drift.
- Use the existing full comparison and profile focused commands and unchanged scripts/lint-project-workflow.sh plus tests/smoke.sh through the exact task-owned locked environment. Main owns all implementation, actual captures, native exact-target clearance, validation, granular commits and publication.
- Decision audit and real reproduced feasibility stay outside numbered plans. Publish the authored plan before product edits; original authoring/evidence inputs are private0600. Preserve original native account context for the adapter. On closing preserve every old Validation Notes byte and append final evidence, complete/archive normally, then separately publish/retire and update Issue15/17. No push, PR/merge/release, deployment, payment or controller self-adoption.

## Tasks

- [ ] Publish the checked bounded plan and prepare its exact task checkout after accepted516 without reopening prior sources.
- [ ] Repair only the existing comparison explicit-input uniqueness predicate and its existing behavioral/installed-consumer tests; exercise actual same-input before/after CLI and update the existing changelog after smoke proof.
- [ ] Obtain genuine final-target independent clearance and pass both unchanged declared focused and mandatory commands in the task-owned locked environment, including actual fresh/update consumers, then accept the matching product commit.
- [ ] Append exact proof without rewriting old Validation Notes, complete/archive normally and commit the closing transaction. Later managed source publication/retirement and Issue updates are separate actions, not completed promises.

## Validation Notes

- The user requests autonomous reduction of remaining Issue functions and unknowns with Orca supervision. Main independently reproduced this actual comparator defect after read-only helper advice; source516 is accepted and retired. Repair only the existing predicate, not unrelated statistics/resource functionality or controller behavior.
- Decision audit is retained outside active plans as issue15-duplicate-input-decision-audit.txt. Exact before CLI captures and the bounded interpretation are retained under parent external evidence; all offline synthetic data and provider/causal/adoption limits remain explicit.
- Source is checked516 publication22ddd54a29258f640bdaf3dd3b7b4f36e23442e3. Actual post-retirement current-work restored accepted516, eight retained obligations, cumulative corrections80/diagnoses8/formal reviews128/reconstructions5/requests139 and unknown historical consumption. No held source, account/provider, payment or permission was changed.
- The first provisional authoring check refused a self-declared overlap between writable shared comparator and readonly context_files before any plan write. Retain original input and actual refusal; the corrected input removes only that redundant context entry, not any accepted protected input, requirement, product scope or validation command.
- Before publication, the parent corrected one provisional feasibility sentence: the real existing product CLI did run, while no provider call or product change occurred. Earlier private authoring inputs and check outputs are retained; this factual correction changes no requirement, scope, acceptance, witness or reserved plan identity.
