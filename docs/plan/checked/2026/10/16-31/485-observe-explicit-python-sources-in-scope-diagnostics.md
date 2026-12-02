# Observe explicit Python source measurements and syntax through existing scope diagnostics

status: checked
primary_invariant: Advisory syntax observations inspect only explicitly declared Python paths through stable bounded data reads, never import or execute inspected paths, invent resolved dependencies, mutate input or admission, or promote unavailable data; no-option output and retained stopped authority remain unchanged.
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
  - {"evidence":"Actual published create-root-plan.py check --scope-candidates exited0 with17 correspondence rows and zero Python source observations for an existing accepted input containing explicit Python targets. The immutable baseline output is retained outside the checkout.","kind":"existing_mechanism"}
  - {"evidence":"Existing plan_scope_candidates.Source:20-53 uses descriptor-relative O_NOFOLLOW reads, single-link regular-file checks, a caller byte bound, before/after/live identity and UTF-8. render_candidates:115-126 caches these sources and331-334 owns the explicitly optional advisory report; no new entrypoint or runtime controller is needed.","kind":"existing_mechanism"}
  - {"evidence":"Existing PlanAuthoringTest.scope_fixture and installed-scope nonmutation case provide root/generated consumer data. The real generated plan_authoring.py --help confirms --root plus check --profile generated --scope-candidates. Existing Copier fresh and three update lanes deliver this already-inventoried helper; exercise their actual installed CLI, not a copied implementation.","kind":"existing_mechanism"}
completion_conditions:
  - Only the existing explicit --scope-candidates diagnostic adds one source-bound observation for each normalized declared .py path, with bounded UTF-8 byte/physical-line measurements and AST function/class/import locations; ordinary output and existing correspondence rows retain their meaning and no implicit counterpart/directory becomes an inspected target.
  - Inspected source paths are treated only as data: side-effecting code is not imported or executed; missing, linked, oversized, non-UTF-8, unstable or unparseable inputs retain unavailable facts without rejecting an otherwise valid authoring input, inventing dependencies/cycle or policy proof, changing input/plan/reservation/files or granting authority.
  - Root, generated-layout, actual fresh and supported updated installed authoring CLI consumers produce equivalent bounded syntax observations using their own delivered helper, preserve existing checks and stored inputs/files, and retain runtime module identity, complete graph/cycles, agreed-boundary enforcement and responsibility-split judgment as explicit separate obligations.
completion_witness_map:
  - {"condition_sha256":"sha256:b45bb6ea2eb8a410b41d3ee3038f36c2d3fb92cf8f649440969f5da7ae66156c","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:0b33835b21360e3402e5ae43beb7fd054a61d25b214b19c77b68ac08a11c47a0","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:7d53b6e6c520bddf6299a288e8a03db4d82f667c581285ba7cada20b37965190","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - tests/validation_tools/plan_authoring.py
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - tests/copier-update.sh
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
  - docs/plan/checked/2026/10/16-31/483-evaluate-explicit-required-ci-at-retained-head.md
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
  - Root and actual fresh/updated installed optional scope diagnostics expose source-digest-bound byte/physical-line metrics and Python declaration/import positions for explicit declared paths only, never execute inspected paths or modify inputs/files/admission, and preserve unavailable/runtime/graph/boundary unknowns without new authority or changing ordinary behavior.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ff47405bcda199777aa26e6bb19aa6949611446a37da1f5bb22b273e82cfb627","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring before implementation; admit one serial parent-direct execution inheriting accepted483 and the unchanged canonical reviewer registry, without reopening any retained stopped source.
  - Unknown deployment, comparison, account, data-use and fee conditions continue to block their affected operations only; this local syntax observation grants no new external or adoption authority.
checked_summary_ja: 明示したPythonソースの計測値と宣言位置とimport位置を返す

## Decisions

- Explicit normalized .py paths already declared in the current authoring input write_scope, never implicit counterpart or directory expansion.
- MAX_PYTHON_SOURCE_BYTES means the 2 MiB per-file resource bound for this advisory source observation, not an admission, splitting, review or authority limit.
- _describe_python_source means the local action that computes bounded Python source measurements and AST locations without importing or executing the inspected path or granting authority.
- python-source-observation means an advisory per-file record of available source digest, byte and physical-line measurements, AST declaration/import locations and explicit unresolved runtime, graph and boundary facts; parsing grants no authority.
- Reuse the existing descriptor-bound Source reader and optional scope report. Add no CLI, plugin framework, controller, ledger, stored index, implicit tree scan, policy gate or automatic split. Inspect only explicit .py write_scope inputs, not inferred counterparts or registrations.
- Count physical CR, LF and CRLF lines and exact UTF-8 bytes. Report AST function/async-function/class names and source line spans, written import/from aliases with relative levels and source spans, and known potential runtime-loader call spellings without literal arguments or source bodies. AST locations do not prove decorator coverage, lexical/runtime binding, conditional execution or callable identity.
- Unavailable source leaves digest/measurements unknown where not observed; syntax/parser failure keeps any actually measured source facts but no proven empty definition/import graph. Unknown data is advisory and does not reject an otherwise structurally valid authoring input. A per-file stable read is no atomic cross-file snapshot or executed-source guarantee.
- Identify that alias/indirect loading and complete runtime relationships are not exhaustively detected. Do not resolve imported strings to files, report absence of cycles, enforce invented dependency directions, select a responsibility split or claim context/time/cost savings from syntax data.
- Preserve ordinary checks, old scope-candidate rows, input bytes, normalization, paths, reservations, plans, storage and authority. Extend existing behavior tests and the actual fresh/three-update installed-consumer loop; existing registration alignment remains mandatory and all declared validation stays unchanged.
- Use serial parent-direct under adopted necessity-1, inheriting accepted483 and the original canonical reviewer registry. Preserve source478 original bytes/candidate/High/Medium/service refusal and unknown history. The old rejected detailed-message operation is not resent, rephrased or rerouted; no operational adoption, remote write, payment, credential or external-effect change is inferred.

## Tasks

- [x] Implement mirrored bounded Python syntax observations in the existing optional scope report, preserving explicit targets, old diagnostics and all unknown/authority boundaries.
- [x] Add consumer-visible root/generated cases for actual metrics/positions, source-only nonexecution, unavailable/parse/resource boundaries, no implicit inspection and unchanged ordinary input/files/admission; exercise actual fresh and supported updated installed CLI consumers.
- [x] After real CLI proof, mirror the existing diagnostic specification and document the behavior and retained Issue16 obligations in the changelog.
- [x] Obtain genuine independent exact-target review and all unchanged focused/full witnesses, then commit and accept only the reviewed in-scope product.
- [x] Complete/archive and managed-publish this exact task after archive-context validation; preserve the owner's continuing Issue reassessment directive without treating this bounded feature as whole-Issue completion.

## Validation Notes

- After Plan483 archive-context lint/smoke both exited0, managed publication fast-forwarded local dev to fa2e26efd07645c547b620727e287621d2a7881a and removed its exact task branch/worktree. Fresh GitHub reads returned20 open Issues and retained Issue16 requirements; current-work restored accepted483, no pending local tasks/hold and select_next_authorized_requirement.
- The parent selected this genuinely independent Issue16 function after actual publication and prepared a separate exact managed authoring checkout. The full decision audit, original Issue and owner quotation, baseline and semantic contract are local evidence outside numbered plans.
- Tier1: exactly one acceptance item, ordinary risk/ambiguity, unchanged input/schema/storage, authoring decision, mandatory validation and external/safety authority. Existing helper byte/mode alignment and real installed delivery must still pass.
- This feature does not finish whole Issue16: complete resolved dependency/cycle evidence, actual agreed-boundary checks, representative-change observations and appropriate responsibility separation remain required. Plan478 and all its findings/refusal/originals remain retained non-runnable; no old review or diagnostic can clear them.
- Authoring-only scripts/lint-project-workflow.sh and tests/smoke.sh both exited0 in this exact checkout through uv run --locked. External authoring-01.json (sha256:78ef639593bc27a5b40535d87b6e20afc7857b0fd9097317e0ed42ce4ce21c70) binds the real command results/output digests to original input sha256:b5584eda5e14507cbf53c8b19044f68f9d2d6539b7b1e93c47a3015a6ebb5fc2. Plan/index were staged before clone-aware validation; no product implementation or product evidence is claimed.
- Before admission, the parent's first own requirement text exceeded the existing400-byte field bound. Its exact rejected input/result remain retained; compression preserved all requirements and sealed referents. A stale record-draft attempt also refused before a transition; the existing reopen/reseal/rebind path retained the former draft digest and produced the checked current hash. Neither failure initialized execution, changed product or reset historical consumption.
- Existing helper/spec pairs and update inventory entries already cover the mirrored change. The existing test domain is loaded by the registered validation-tools suite; the new installed CLI exercise will use the delivered authoring module and helper against disposable data, not copied root implementations. Native authoring correspondence:177-208 does not request optional scope output and therefore keeps its current bounded declaration-only contract.
- Parent accepted product6232400697d229e53128512642f662f617887fe5, containing only the seven admitted paths, at sha256:7e41c7c45a441b47cac9cc495bdd8bce03fb379802f231bbaaf65eadef5d0fda. Genuine independent native review returned REVIEW-VERDICT: none; actual process, manifest, turn-zero receipt and unique inherited canonical-registry admission were verified. No provider-resolved model, named-profile execution or cost is inferred.
- Actual root/generated CLI smoke observed Unicode/CRLF byte/digest/physical-line and nested/relative/star import positions, with side-effect marker absent and input/source bytes/inodes unchanged. The real declared source files were also inspected: both mirrored helpers produced digest4036a2d8d9c0a60c696de3c7e3db655e0918e41655be2eef3b64c7d9281dc0db and394 physical lines; complete runtime/graph facts stayed unverified.
- An early own fixture incorrectly expected pre-existing symlinked-write-scope admission:35 tests reported two failures. Only that fixture expectation was corrected to require both ordinary and diagnostic refusal; no guard or previous test was weakened. The subsequent authoring/in-repository diagnostic passed42 tests. Registered early checks passed all eight commands; their old-target installed-consumer observation never replaced final formal evidence.
- Final python3 tests/test-validation-tools.py passed656 tests; tests/copier-update.sh --require-copier passed one real fresh installation and seven real update lanes, including earliest-supported, oldest-supported, latest-stable and mature-customized-project, using each delivered authoring CLI/helper. Both unchanged mandatory product lint/smoke commands exited0 in this task's own locked environment.
- External execution issue16-python-observations-485-20261023 retains focused-01.json (sha256:b97d3b0f876369ffaa2b94416aaeba25ad1250a92bfa9c8502439b4bf598cfdd) and authoritative-01.json (sha256:4d60bb9ca93564648516de21c6b5d09328ceed2f9621a8656af2ff5e24f9ba6f), bound to genesis and exact reviewed target. Parent admitted those actual results and the descendant committed acceptance; completion gate passed.
- One Orca route scope settled failed and was released, with original masked cause and native outcome unknown. Read-only diagnosis separately confirmed the new evidence parent was0775 although the existing predicate required0700. Parent narrowed only its own directory, exercised that pure predicate successfully, and admitted a separately tracked same-wrapper route02; it did not alter runtime/account/sandbox/policy/registry or erase the earlier failure. The later runtime scope completed route02 plus review01 and was normally released. Their tracked write scopes were empty.
- A formatting-only review preparation refused the retained declaration's private-file predicate and started no runtime. Parent preserved that original and its exact b5584eda5e14507cbf53c8b19044f68f9d2d6539b7b1e93c47a3015a6ebb5fc2 bytes, used the existing bounded stable reader to create a byte-identical private supplied declaration, and retained the same reserved review round. Structural correspondence passed; original authenticity remained not_observed.
- Reviewed local feedback draft native-evidence-parent-preflight-order has digest526a90c9f38be5ad968222efe3a436c492048317b6823248748987f84348d841 and explicit unknown revision/attribution. No docs/template-feedback record or external report was persisted. Original478 bytes/candidate/High/Medium/refusal, other retained requirements, known consumption and unknown effects remain unchanged and non-runnable.
- Final lifecycle bytes are provisional until unchanged archive-context lint/smoke and managed publication retire this exact task worktree/temporary branch. This accepted bounded observation does not close whole Issue16, authorize control adoption or replace runtime dependency/cycle/boundary evidence, representative-change evaluation, actual responsibility separation, PR repair/publication or deployment/comparison prerequisites.
