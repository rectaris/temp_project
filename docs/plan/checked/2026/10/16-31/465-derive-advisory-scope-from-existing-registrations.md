# Derive advisory plan scope candidates from existing distribution and consumer registrations

status: checked
primary_invariant: Existing checked-authoring diagnostics derive evidence-bound scope candidates and explicit unknowns from existing registrations without changing declared write authority, structural admission, accepted safety, validation or execution control.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - skill_authoring
  - task_worktrees
  - external_services
  - referent_first
  - japanese_prose
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"At published af0d07b the actual existing root check accepted an isolated reusable-skill-only declaration and reported no ownership, Copier protection or validator candidates. No numbered plan was written; existing-authoring-probe.json retains the observed report.","kind":"reproduced_defect"}
  - {"evidence":"check_authoring_input and render_report already bind checked input and requirement/scope/witness correspondence; root create-root-plan and generated create-plan.sh --check use that same mirrored library. Preserve default and print-digest behavior.","kind":"existing_mechanism"}
  - {"evidence":"copier_inventory SOURCE_REQUIRED/GENERATED_REQUIRED, REUSABLE_SKILLS, current ownership/skip patterns, both validator fingerprints and the actual copier-update-source-inventory provide bounded evidence. Preserve literal versus computed and root versus installed distinctions.","kind":"existing_mechanism"}
  - {"evidence":"Preserved source452 omits copier.yml, ownership and both validators; accepted453 retains the exact corrected scope. Existing authoring dual-layout tests and real disposable copy/update mechanisms can expose missing consumer inventory without reopening old runs.","kind":"existing_mechanism"}
completion_conditions:
  - Opt-in existing authoring checks derive concrete skill/counterpart, inventory, ownership/protection and update-consumer candidates with source locations and declaration comparison while leaving write_scope and default admission unchanged.
  - Missing, unsafe, unsupported or dynamic evidence remains unknown; existing wildcard coverage does not demand edits, generated consumers invent no root registrations, and diagnostics cannot grant scope or execution authority.
  - Root and generated preflight guidance invokes the opt-in checked-authoring diagnostics after maintained state and operation checks, without replacing structural checks, review or mandatory validation.
  - The helper, authoring option and guidance reach fresh and updated consumers through existing inventories and checked update paths with product-owned data and validation preserved.
completion_witness_map:
  - {"condition_sha256":"sha256:fa416b32972d2562f01ff16c6c449324760f39c489c735166019b407c821d49b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:0a79ae99c00e2607261121085211699848ea8e7a26e70bdae906bdd982a6af5e","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f9281d5bbbe99c7a67a7b1c6787cc0a9e421cdfa75f55a215d214d024793bc58","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"condition_sha256":"sha256:f1283cb3bc6c58c7f40d209b7900fbc0b74d026a618d9087a299ef10a741f75c","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/create-plan.sh
  - tests/validation_tools/plan_authoring.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/create-root-plan.py
  - scripts/check-root-agent-policy.py
  - copier.yml
  - template/.project-agent-workflow/ownership.yaml
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - tests/copier-update.sh
  - tests/validation_tools/support.py
  - docs/plan/replanned/2026/10/01-15/452-summarize-explicit-omp-session-observations.md
  - docs/plan/checked/2026/10/01-15/453-complete-explicit-omp-session-observations.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
  - .codex/skills/natural-japanese/SKILL.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Plan452で漏れた既知の配布・所有・検査対象を、計画前の候補として提示できる。
  - 更新試験が使う利用側と変更先の不一致を説明でき、実際の更新先で確認できる。
  - 不要な候補まで書込み必須にせず、対応済み・要確認・不明を区別する。
  - 宣言した範囲を出力から自動拡大せず、既存の構造検査と承認境界を維持する。
  - 同種の範囲漏れと追加保守の負担を観測する。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:c5b25b17abd7f0b66ba62cfe0e17ed60c699d612f9b6e0073b0bb9c779d4d02b","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:ad25472cfac7e6f656c64bfb2b93fc558219c5f055dbe12529e20555c8645ae2","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:a43eb2acf075f98f4dac9a8fd459d301a20196b979e4aec7b14f99d6b0432a8c","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:329f30872f89816e4f85b90b2295ff17f3f2d80614c5711c2292fa006920bf1e","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:95078600b7a5c0d5df88a099d8d914ddfaefaf20b3f627602b97494becf3782e","authoritative_only_reason":"Only actual final declared operations establish late failures and complete burden observations; static extraction or a focused selector result cannot establish comparative efficiency.","stage":"authoritative","witness":"scripts/lint-project-workflow.sh"}
checked_summary_ja: 既存の配布と利用側の登録から変更範囲の候補を示す

## Decisions

- Implement Tier2 serial parent-direct under adopted necessity-1 and unchanged controller60761972217e4aa8686213d2fa00bef02d474fe6. Retain accepted464 as predecessor, canonical reviewer registry and all prior stops, failed requests, findings and unknown consumption. No writable helper or new execution authority.
- Add opt-in check --scope-candidates to the existing authoring command and generated create-plan.sh --check wrapper. Put bounded deterministic inference in one mirrored helper; retain the normal report, input digest, existing reservation, render/write semantics and print-digest contract.
- Read existing literal registrations, declared ownership/protection and actual update-source inventory as source data, never execute candidate checkers for discovery. Report source/path reasons, covered relations, review candidates and unknowns inside the ordinary authoring report. Do not create a second registry, ledger or acceptance format.
- Compare candidates with the explicit write_scope without expanding it or making every candidate an edit obligation. Root-only registrations stay root-only; generated consumers report absent correspondence as unknown. Dynamic callers and semantic necessity remain parent review work.
- Exercise original452-shaped omitted scope, a missing update-source CLI registration and actual fresh/updated installed entrypoints in disposable consumers. Keep prior accepted products and stopped sources unchanged. Preserve ownership, update-conflict and unchanged mandatory validation rules.
- Record actual omission detection, additional diagnostic work, final formal outcomes and unknown efficiency. Proceed to the next authorized startable feature after local publication; remaining40 requirements are preserved, not new prerequisites.

## Tasks

- [x] Implement bounded mirrored advisory extraction from existing registrations with honest unknowns and no automatic write authority.
- [x] Connect the opt-in existing root/generated authoring report, preflight guidance, inventories and counterpart alignment; exercise normal/omission/wildcard/missing/unsafe cases and actual installed copy/update consumers.
- [x] Obtain genuine exact-final-target native independent review through the canonical registry and pass every declared focused and unchanged authoritative command in this task worktree own locked environment.
- [x] Record all five acceptance outcomes and actual burden/late failures, commit exact reviewed scope, complete/archive and managed-publish locally with exact checkout and branch removed before continuing authorized work.

## Validation Notes

- Authority is the current owner directive continuing the existing feature sequence after accepted Plan464. No new permission, payment, backend, external destination or controller/production adoption is inferred.
- Issue35 original requirements and all five acceptance texts are retained verbatim from the authenticated 2026-10-15T09:12:30Z source. Issues37/38 were read only for priority and dependencies. Full audit, baseline probe and bounded helper evidence stay in the direct author task artifacts.
- Two native repository_exploration helpers had empty write scope and independently identified inventory/ownership and authoring/update-consumer seams. Parent checked important claims against exact source and rejected speculative file edits; named-profile/provider-resolved execution remains unobserved.
- The source452/accepted453 comparison is historical evidence only. Do not modify or rerun stopped sources or reimplement #33/#32/#39/#40 unit1. Keep every unknown relationship and remaining40 obligation explicit.
- The new helper path is already ownership-covered by .project-agent-workflow/**; no copier.yml, ownership policy or validator edit is inherently necessary for this feature. Their existing declarations are diagnostic inputs, not permission or automatic write requirements.
- Before any applicable v1.4.5 copy/update migration, read the complete existing guardian rule. Use exact-source disposable consumers, never live project updates or changed validation authority. No push, PR, merge, release, external issue write or public URL change.
- Accepted product: `c8415f88ff39c1f31a82b5d027357e15e41fc3b3`; exact fourteen-path target `sha256:d3e4251b46317ecc6310f05034b9b78cdff5722170257896f21afba81618cde2`. The original execution `issue35-scope-candidates-465-20261018` recorded committed implementation acceptance after the exact clearing review and both formal stages.
- Independent native review v11 returned `none`; the canonical registry admitted runtime session `sha256:60d77fa2ca8a28c19bc4c990f515053f180e3d8e89fe2d3f69c0bf191cca8101` and packet `sha256:96f30b5c98c8318eb107c554516a747005279dca4dd9230234b5893b68b2dbc8`. All ten earlier Medium outcomes, actual failed requests, diagnostic failures, corrections and unknown historical consumption remain in the same ledger and registry. No new authority, reset or capacity bypass occurred.
- Formal focused validation ran the three declared commands unchanged through this task worktree's own `uv run --locked`: validation-tools 274.622s, root policy/holdout 1.604s and template alignment 50.714s, all exit 0. Unchanged authoritative lint 918.465s and smoke 156.758s also exited 0. Both reports were admitted against the exact reviewed target; there was no authoritative failure in this run. Earlier diagnostics were not promoted into these reports.
- Acceptance 1: `original452-scope-smoke-v3.json` ran the actual current root CLI against the verbatim fourteen-path archived452 scope and exposed omitted copier.yml, ownership and both validator families. The fixture input is synthetic, not authenticated original authoring bytes. The archive, input, declared scope and digest stayed unchanged; no numbered plan was created and no accepted prior unit was rerun.
- Acceptance 2: `consumer-v14/consumer-smoke.json` binds all fourteen exact product file digests to disposable source `72e82761f879c899d363e8b692411d3805a52bc2`. The old installed flag exited 2; intentionally omitting the updated wrapper was rejected; the complete isolated update was verified. Fresh-copy entrypoints, repeat update and project-owned code/policy/plan preservation were exercised. Disposable tags were local test inputs, not releases.
- Acceptance 3: executable Python declarations and pins remain `unknown`; only proven data-only declarations and actual ownership patterns can be `covered`. Missing proven registrations and tentative counterparts request review, not edits. Root-only, Jinja, project-owned seed, direct hook, unsafe metadata and 65536/65537-byte ownership boundaries were exercised without inventing mandatory write paths.
- Acceptance 4: ordinary and opt-in checks retain the same input digest and explicit write scope. The actual fresh installed CLI, with bytecode suppression and cache redirection absent, writes no paths or bytes, including ignored files. Both shared check loaders avoid bytecode emission; the failing-before and passing-after captures and permanent ignored-file regression remain available.
- Acceptance 5: the mirrored helper has 331 source lines and two mechanically aligned copies; authoring diagnostics passed 31 behavior tests in 7.419s. Eleven native source reviews were required; ten identified Medium defects, resolved before the final clearing review. The partial Python-effect interpreter was removed rather than extended. Measured diagnostics and formal durations record added work and zero late formal failures, not comparative efficiency or eliminated maintenance.
- Evidence stays under `.agent-artifacts/issue35/` and `.agent-logs/issue35-*`, then under their task-specific `retired-tasks/465-derive-advisory-scope-from-existing-registrations/` paths after managed publication. External receipts/reports remain in the original execution directory. The original authoring evidence's insufficient mode was neither changed nor copied to manufacture admissibility; optional authoring correspondence remains unestablished.
- Helpers were read-only: two bounded repository-exploration slices and eleven exact native independent reviews, each with empty write scope. The parent implemented, reproduced counterexamples, admitted actual receipts, accepted unchanged formal validation and committed the exact product. Source-only reviews did not claim runtime validation or provider-resolved execution.
- This archive is the implementation/lifecycle record, not independent proof that publication finished. Final success requires the subsequent managed local publication transaction to confirm the exact source-branch commit and removal of this checkout and temporary branch. No push, PR, merge, release, purchase, account/backend switch, link change or external issue write is authorized or performed.
