# Observe static relative-import relations and cycles among explicitly declared Python paths

status: checked
predecessor_plans:
  - docs/plan/checked/2026/10/16-31/489-repair-relative-import-diagnostic-carrier-prose.md
primary_invariant: Optional diagnostics derive only source-bound static relative-import relations among explicitly declared Python files; inspected code is never executed, unresolved/runtime facts never become absence or authority, and ordinary authoring, retained stopped work and validation remain unchanged.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"At dev cec1d31859ac6586be1c75dbb6bd12de5657c224 actual root check --scope-candidates against retained Plan485 input exited0 and emitted3 Python observations/32 import rows but no inter-file relations or cycle record; existing code only reports per-file syntax.","kind":"existing_mechanism"}
  - {"evidence":"plan_scope_candidates.Source performs bounded no-follow stable data reads; _describe_python_source extracts relative levels/modules/aliases without execution. render_candidates already limits Python inspection to declared paths; reuse the same snapshots and set, not directory discovery.","kind":"existing_mechanism"}
  - {"evidence":"tests/validation_tools/plan_authoring.py _installed_scope_observation_case already runs actual installed CLI in fresh and three supported Copier update lanes; extend that helper in place, preserving current source/consumer registrations and shell caller.","kind":"existing_mechanism"}
completion_conditions:
  - The existing optional scope diagnostic connects lexical relative ImportFrom module syntax only to uniquely matching explicitly declared parseable Python paths, binds both endpoints to observed path/digest and import position, distinguishes package init/module and imported attribute uncertainty, and marks absolute/dynamic/context/runtime facts unknown without implicit reads.
  - Deterministic records identify self-loops and multi-file strongly connected components only in the observed static relation subgraph, retain missing/ambiguous/unparseable/undeclared and attribute-selection observations as unknown, never equate a subgraph with complete or executed dependencies, and preserve ordinary output, all input/files/admission and nonexecution.
  - Root, generated-layout, actual fresh and all supported updated installed CLIs exercise relative levels, module/package ambiguity, self/multi-file cycles, acyclic input and module-attribute uncertainty using their delivered helper; mandatory checks and Copier preservation remain unchanged and whole Issue16/runtime/refusal obligations remain separate.
completion_witness_map:
  - {"condition_sha256":"sha256:1d5e0580b6599775c5e31c3f5b634b998994bf605a197262d3b97ac5d9b56d8f","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:88176e4feaf0a6c7fc056e79b529876d5084c31ed7333053f0974ac980541544","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:173a63d55d7f9fd33115ee4a1faa0667158f8c15167f9fc53d15c0f5a75faea3","witness":"tests/copier-update.sh --require-copier"}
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
  - docs/agent/delegation-policy.json
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/create-plan.sh
  - tests/test-validation-tools.py
  - tests/smoke.sh
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/485-observe-explicit-python-sources-in-scope-diagnostics.md
  - tests/copier-update.sh
required_specs:
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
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
  - Root and actual fresh/updated installed optional scope diagnostics expose explicit-path/source-bound static relative-import relations and observed subgraph cycles with unresolved attribute, context and runtime selection preserved; inputs and inspected code are never executed or modified, ordinary behavior and Copier preservation remain, and no complete-graph or new authority is claimed.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:d546537ba266790879b7dbff5fc559894561ecf483decaa838e16552916aa0b1","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring after outer approval before product implementation; admit one serial parent-direct execution inheriting accepted485 and the unchanged canonical reviewer registry without reopening any retained stopped source.
  - The outer coordinator must approve authoring publication and product acceptance/commit/archive/publication on exact evidence. No new external write, payment, credential, provider/refusal workaround or runtime/controller adoption is authorized.
checked_summary_ja: 明示したPythonファイル間の相対import関係と静的な循環を示す

## Decisions

- static relative-import relation means an observed source-bound lexical relative module reference between explicitly declared parseable Python files, without proving runtime resolution or execution.
- observed static subgraph cycle means a self-loop or multi-node strongly connected component among recorded static relative-import relations, without proving any executed cycle or whole-project absence.
- unresolved import observation means a retained written import or potential runtime-load observation whose target or execution remains unverified within the declared source set.
- Use the existing --scope-candidates output and Source snapshots. Enumerate only explicit .py paths; inspect no inferred module, package init, import root, counterpart or directory. Add no CLI, schema, controller, registry, state store, importlib execution or implicit discovery.
- Compute relative module candidates lexically using the importing file directory and written relative level. Match only declared exact module.py and module/__init__.py paths; retain missing, ambiguous, unavailable and parse-failed destinations as unknown. A unique match is a static source relation, never proof of runtime package binding or actual dependency.
- For from module import name, separate the named module reference from attribute/submodule export selection. Do not claim that an imported attribute denotes a module. For relative forms without a written module, retain name-versus-submodule uncertainty rather than guessing edges. Keep wildcard import semantics unknown.
- Mark execution context for all reported imports as unknown, explicitly including conditional, nested and type-only statements. Preserve absolute imports, dynamic and indirect loading, lexical-root/package identity and executed-source selection as unknown; no absent cycle or complete-graph claim follows.
- Use deterministic strongly connected components for the observed relation subgraph instead of enumerating every simple cycle. Report singleton components only when a self-edge exists. Nodes retain observed path/digest, relations retain import line/source and target evidence, and unknown nodes never become a proven empty graph.
- Preserve existing per-file observations and scope-candidate meaning, ordinary checks without --scope-candidates, authoring input, reservation/index/plan bytes, admission and all mandatory validation. Extend existing behavioral tests and registered fresh/three-update installed helper without a shell caller or inventory edit.
- Use serial parent-direct under adopted necessity-1 after checked authoring publication, inheriting accepted485 and the canonical reviewer registry. Preserve source478 original bytes, stopped candidate, High/Medium, actual service-refusal boundary and unknown history without retry, rephrasing, rerouting or reset.
- The outer coordinator selects the target and retains final interpretation, validation acceptance, commits/publication approval and Issue edits. Do not stage or commit before its explicit approval. Local managed publication grants no push, PR, merge, release, adoption, payment, credential or external effect.
- This bounded feature does not satisfy the whole Issue16 dependency/cycle checkbox. Actual runtime/full-project dependency proof, agreed-boundary enforcement, responsibility separation and operational/productivity outcomes remain unmet; report only exact new subfeature eligibility.

## Tasks

- [x] Implement the mirrored explicit-only relative syntax relation and observed-cycle report using the accepted Source and optional diagnostic path, retaining all unknown and authority boundaries.
- [x] Extend root/generated and existing actual installed consumer scenarios for self-loop, multi-file cycle, acyclic input, relative levels, module/package ambiguity, missing/unparseable targets, module attribute uncertainty and side-effect sentinel; preserve unchanged ordinary checks and all inputs/files.
- [x] Mirror the existing diagnostic specification and changelog with concrete relation/cycle definitions and remaining whole-Issue/runtime obligations after actual before/after CLI proof.
- [x] Obtain genuine exact-target independent clearing review and every unchanged focused/full witness in the own locked environment; return all evidence and exact target to the outer coordinator before product acceptance, staging or commit.
- [x] Only after outer approval commit/accept the reviewed product, complete/archive, validate final lifecycle context and managed-publish the accepted exact task; retain refusal boundaries and report subfeature eligibility separately.

## Validation Notes

- Coordinator selected this exact six-path bounded Tier1 #16 feature in Orca reply msg_297a5e2913e0 to msg_72b6c636f3e0. Source dev cec1d31859ac6586be1c75dbb6bd12de5657c224 was clean; adopted current-work returned accepted485, no current hold/open review and select_next_authorized_requirement, with retained478 separately non-runnable and unknown history true.
- Actual pre-implementation root CLI yielded3 explicit observations/32 import rows and no relation/cycle output from the retained485 authoring input. Existing code and registered installed helper substantiate the bounded implementation; final consumer/review/validation proof remains required.
- Tier1 with one acceptance item, ordinary risk/ambiguity, no changed security boundary, validation authority, external effect or authoring decision. Full decision audit and referent contract stay in local artifacts outside the numbered plan.
- All source478 originals/candidate/findings/service refusal and historical unknown consumption remain retained; this independent feature neither retries that operation nor supplies whole Issue16, #14/#15 comparison, deployment, runtime correspondence or productivity acceptance.
- No staging or commit is authorized at authoring time; report the checked exact input, scope and actual authoring validation before the outer coordinator decides publication.
- Source execution issue16-relative-imports-487-20261023 stopped with repair_required after python3 tests/test-validation-tools.py exited1 at the ordinary carrier consumer. Fresh independent native diagnosis confirmed the multiline inline-code span in the paired guidance; the parent recorded confirmed diagnosis 4a31f30d9d4236ba485671a926a09125be6c399f1bd1f9a216a0f611ad4aa50f and bounded classification 0976cd44d486d1a8d632f11cac416ad2ba2f66e67cf6fb608a91666c1bc00b58.
- The original six-path candidate 4e350e456947c220ab86dd623fc9d97848183051fa4bb86df7aa9fff1729d782, raw index, per-file bytes and modes, state, journal and custody remain frozen outside this lifecycle-only authoring transaction. Plan489 repairs only the paired carrier prose, preserving the full conditional contract and all source requirements, acceptance, scope, safety, focused/full validation and external-effect authority. No earlier failure, inconclusive diagnosis, refusal or consumption is cleared; source implementation resumes only through a separately accepted/checked repair and fresh checked_repair_resume admission.
- Separate repair489 is independently accepted at product commit 7ffd704fbd7dc72388bbe8eba7cb9cee4e402970, uniquely checked at docs/plan/checked/2026/10/16-31/489-repair-relative-import-diagnostic-carrier-prose.md and normally published to local dev at d92842cf77fa82cb16b6d13429fc6aebfb807647. Its actual manager receipt confirms task worktree and temporary-branch removal; unchanged focused/lint/smoke proof and original failures remain retained.
- Before any source lease advance, main independently rechecked the original six-path candidate4e350e456947c220ab86dd623fc9d97848183051fa4bb86df7aa9fff1729d782, raw index8918b7d780d49a9792085e168c217ac3f141f716a672fc814007ceae7c61eab8, all eight recorded file bytes/modes/inodes and original stopped state/journal. Private beforeimages and receipt b908604249a434bf9af13ad15d9bb4658e9550191af7bc2b31f8a79c76db0e51 preserve custody; expired lease and non-atomic cross-file limits grant no write authority.
- This lifecycle-only activation retains every original requirement, invariant, acceptance, scope, specification, focused/full command and external-effect boundary. It rebinds only the satisfied repair prerequisite and removes its resolved deferral annotation; source implementation still needs published activation, normal managed ownership and fresh checked_repair_resume admission with the same canonical reviewer registry and cumulative/unknown history. Preserve accepted repaired docs rather than restoring the original diagnosed pair; no Issue or whole-feature acceptance follows from this authoring.
- Main ran the published pure lifecycle-preservation predicate against the original admitted plan and confirmed every protected manifest field, original task/non-note body and other index row unchanged. Both unchanged activation-authoring commands then exited0 in this direct task's own locked environment: scripts/lint-project-workflow.sh, including656 validation-tools tests, and tests/smoke.sh; actual capture9c24322760c17cbf86f935c62f300c62419f5255a2dae2ac560064616edd8a22. These are lifecycle-authoring checks before graph-code reapplication, not fresh source feature review, validation or acceptance.
- Main accepted only the bounded lifecycle authoring for normal local publication. Source487's original stopped execution remains immutable; publish no source product or Issue completion until its distinct fresh execution has actual exact-target review, real feature proof and all unchanged focused/full witnesses.
- Fresh checked_repair_resume execution issue16-relative-imports-487-reentry-20261024 has genesis67bdd28ff4e03543d33fe9834da9f14aa1815d76a831a6c09e83725f24628be1, published source d0d83f8a1fdd9a6f2c40600320e9eaae7293c277 and unchanged necessity-1 authority. Main retained the original six-path candidate in immutable stash cb7f16e002b38b8c377553bd6d96e75f717bb058 and private custody before composing the accepted repair; only the four product-code/test/changelog paths were reapplied. The diagnosed original doc pair, original stopped execution and original six-path target remain unaccepted and unchanged.
- Main ran the actual ordinary root check --scope-candidates before and after reapplication on four explicitly declared existing sources. Both exited0; the new aggregate reports4 parsed nodes,9 source-bound lexical relations,26 unresolved observations and cycles[] for that observed subgraph only. Existing per-file JSON stayed equal; input, inspected sources, raw index, plan and plan index bytes/modes/inodes stayed equal across each command. Actual after receipt185dd007d61b18ef3b8045c72d2285c766687c20272bf497885db7e99d171bc5 retains nonexecution, runtime/attribute uncertainty and no complete-graph claim.
- One genuine ordinary native product review inspected the admitted plan, all9 specifications and the full current target049d6cd3daeeb37d1c036b61d078bbedaa5343ab4e3036bd6f9924302dc5765f with30 observed read-only commands and final REVIEW-VERDICT: none. Main inspected actual process, complete commands/verdict, receipt and both primary logs, then admitted review64b5f05a8582d8960df7f7e6831c14a9077abb01fe8b3bed43627c975e055034; fresh sessionfd2d046e15a19347514d61961809380bf0051155d8b51839eb47e90aeb425c7d occupies canonical registry event68. Review formatting and collection alone were not acceptance.
- Unchanged focused commands actually passed in this task's own locked environment: python3 tests/test-validation-tools.py ran657 tests successfully, and tests/copier-update.sh --require-copier passed its fresh and supported actual installed update cases. Capture4ff1eff91f049d3c9285cde885612bee8088e670b4f84e935b08888fb35fd17a and exact output digests were checked by main and canonically admitted for this target.
- Both unchanged mandatory commands actually passed in this task's own locked environment: scripts/lint-project-workflow.sh and tests/smoke.sh. Capturee2cb67e9376a15b248c683f2b4e9a8d0255ccddbde86b393d1d3b40acb17e11e, lint output1a401f33500892a4af87e0e616a577c6bb282952fd1a038b6eb5ecacdb0dc5b6 and smoke outputd193890250f62ea176093a1a0a6a16a387bc73cb4088cb177f04bd97d0207c68 were inspected and canonically admitted; no earlier authoring or stopped-source results were substituted.
- Main approved only the exact reviewed four-path product commit, verified the index was initially unstaged and committed2752e4b69a773ae10c763c58a5f3e7221859748b. Canonical implementation acceptance8e0003ee1ce1ac0e340b0c79909ffbc9de78249aa202f7c2fe534b0067bc817e binds that actual commit to target049d6cd3daeeb37d1c036b61d078bbedaa5343ab4e3036bd6f9924302dc5765f. A premature read-only completion check correctly refused missing committed acceptance; after this real prerequisite was supplied, the unchanged completion gate passed. No refusal was bypassed or relabeled as validation success.
- Both actual ignored-setting warning items and the earlier route memory error remain retained without configuration inspection, repair or housekeeping retry. Named-profile execution, provider-resolved model, OS confinement, helper-turn count and unknown historical effects remain unproved. Held source478 and its service refusal, candidates, findings and cumulative/unknown history remain separate and non-runnable.
- The required local template-improvement draft was prepared through scripts/template-feedback.py under .agent-artifacts/template-feedback/private-execution-parent-precondition.json after review of the exact owner permission evidence; checked digest551fb79c9a5d919c2151b234154daef2c95272de37fbc35909d2a0cab85fd63f keeps template revision and attribution unknown. It is ignored local draft material, not a tracked saved record, product repair or external authorization.
- Completion markers and archive bookkeeping are provisional in this task checkout until the installed lifecycle commands, final lifecycle-context checks and normal managed publication actually succeed. The final task's publication and checkout/temporary-branch retirement obligations remain binding; report none of those outcomes before the actual manager receipt. Issue16's whole dependency/cycle, agreed-boundary enforcement, responsibility separation, runtime and productivity criteria remain unmet; no Issue edit, push, PR, release or public-link change is implied.
