# Implement bounded delegated replanning and future-work admission

status: backlog
primary_invariant: Owner-enrolled work autonomously repairs, replans and adjusts exact scopes within a finite root budget, while stopped migration requires fresh concrete admission and no requirement, safety, quality or external-authority weakening.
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
  - {"evidence":"restructure-plan.py already preserves immutable source requirements, maps normalized acceptance to successors, verifies classified stops and journals exact dirty-path promotion without committing product bytes.","kind":"existing_mechanism"}
  - {"evidence":"plan-execution-state.py already requires independent repair/descope evidence and refuses uncertain diagnosis or stopped effect paths; future-work admission can be separate from historical continuation.","kind":"existing_mechanism"}
  - {"evidence":"Checked plan authoring derives scope/condition/witness digests, and root lifecycle plus restructuring tests use bounded synthetic repositories for offline normal and negative transitions.","kind":"existing_mechanism"}
completion_conditions:
  - Parent may autonomously classify and restructure genuinely changed implementation boundaries within the immutable owner scope and requirement baseline, retaining all source acceptance and cumulative budget.
  - Parent may adjust a plan exact-path subset only inside the owner-enumerated envelope; validation authority, security/external effects and accepted requirements never expand silently.
  - Repeated verified invariant/strategy/counterexample failure requires a different permitted repair strategy while budget remains; only no eligible strategy, drift or total exhaustion returns to owner.
  - Explicit fresh owner admission can create future generalized work from a canonical stop with verified consumed/pending spend and current findings; the stopped run is never reopened or treated as passed.
  - The product-changing implementation establishes the complete series goal across budgets, legitimate reconstruction, scope adjustment, strategy change and stopped admission without resetting or weakening acceptance.
  - Root/template policy, authoring/contract and supported effect gates agree on enrolled behavior and keep historical schemas, required evidence obligations and project settings unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:f3c2d7da840a06be9d6cf3e4e214dbb45669a220bbc3576c29308d09d77e9338","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:f79097135b7cf29cdc1d0a95cda068535f51a4fc2c6195e796f46f622e059eb1","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:78a4fa3a3f1efd32b4e482973b57c01c0d2d6bbf35861970b98b6806966953ee","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:609f268f28c55f890ef8f9e59753d376113cc59ce076a4ff78d727102d227275","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:c012a8b578dad420ff5ec1dcc3aa70dc7fc46147bc0754fcee02f46bbd35d44f","witness":"bash tests/root-plan-lifecycle.sh"}
  - {"condition_sha256":"sha256:b771452ac85226f00f1f812b2034c27a68dc07581ab9435fab47e37fb87f95e6","witness":"python3 scripts/check-copier-template.py"}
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
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - tests/test-plan-restructure.py
  - tests/test-sandboxed-plan-worker.py
  - tests/test-validation-tools.py
  - tests/validation_tools/plan_authoring.py
  - tests/validation_tools/worktrees.py
preservation_scope:
  - none
context_files:
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/plan/backlog/432-preserve-owner-budgets-across-plan-lineage.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-plan-restructure.py
  - python3 tests/test-plan-execution-state.py
  - bash tests/root-plan-lifecycle.sh
  - python3 scripts/check-copier-template.py
  - python3 tests/test-sandboxed-plan-worker.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Given independent evidence of coupled invariants or method/scope drift within owner authority, the parent creates admitted product-changing successors with exact inherited acceptance, preservation and root budget without asking again.
  - An enrolled plan can adopt an independently reviewed exact path change inside the owner envelope via immutable amendment; paths outside it, authority edits and requirement/safety/effect changes refuse.
  - Distinct high/medium findings can be repaired within totals; repeated same normalized invariant/strategy/failed case forces a permitted strategy change, not immediate owner stop or renamed-loop reset.
  - Stopped migration requires fresh direct owner admission naming exact predecessor, findings, preserved patch, future exact scope and finite totals; old spend/pending reservations are debited, and unknown history refuses.
  - Migrated work gets fresh exact-target preflight/review and unchanged validation; old and current High/Medium findings cannot be declared satisfied by an owner enrollment or receipt substitution.
  - Mapping every source acceptance and required live-evidence obligation survives successor/descope/scope changes; no successor exists merely to replenish review budget or delete a requirement.
  - Offline serial lifecycle crosses review four, genuine replan, scoped amendment and strategy switch, then explicit stopped admission and final accepted publication; totals survive and all no-authority variants refuse.
  - Unenrolled/historical execution and old contracts remain byte-compatible; root/template checks and worktree/authoring tests verify no settings, validation or ownership weakening.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f5e690dd9318229667e58e36f138c181ad69c762f00764a42e65462e61c21377","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:a6589583d144de03436237788a0e722e1aca669b16a3230d32df4a96f2b397eb","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:5c610dbe855029ac9bdf8ef288b64428cce7992826e42227bdc859393a51a9b2","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:5b6c0bea535df96a359ecccb6040bdf8e3fff700bb016284cd342ab3272f1ee2","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:44613084b4e4a32efe565c2aee63fb10cf39ee4fba5f776ef1511580cd3aeac5","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:ffa09edec5d0277b32878671ec6b0b57c3f59a2339c407cc48a1cad977bdeb93","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:96e166a1322397945fb170c3d7fab9d75225c4e6ea66b7eac650c39b8c399249","stage":"focused","witness":"bash tests/root-plan-lifecycle.sh"}
  - {"acceptance_sha256":"sha256:944ddbdbb1ea805c13e1e99a4e22997da5c16f2b4e2b79a1b23bbc392933d946","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - Admit only after the predecessor docs/plan/backlog/432-preserve-owner-budgets-across-plan-lineage.md is checked and its exact checked archive, accepted commit and verified budget/authorization schema are bound in coordinated authoring.
  - Run serially with an exclusive plan-bound task worktree; resolve Plan 429 shared index and policy/tooling changes before first product write.
  - Use installed parent-direct approval, review and validation controls for this implementation; the newly developed feature cannot authorize, enlarge or accept its own implementing task.
  - Keep this plan in backlog until predecessor docs/plan/backlog/432-preserve-owner-budgets-across-plan-lineage.md is checked. At activation resolve that exact plan id through docs/plan/checked.md and rebind its context and gate reference to the unique checked archive; never run merely because a slug or new session exists.
checked_summary_ja: 委任内の再計画と停止後の将来作業の承認経路を実装する。

## Decisions

- Complete the approved feature in this product-changing final slice; the first foundation slice alone is explicitly insufficient and no separate integration-only numbered plan is created.
- Add a new reconstruction/amendment contract schema with immutable owner enrollment digest, root budget identity, transition claim, exact owner-envelope subset and inherited requirements/safety/evidence; old schema-one-through-four contracts verify unchanged.
- Allow parent-authorized scope subsets and only owner-enumerated additional exact paths. Reconstruct plan boundaries rather than changing requirements, accepted safety, validation responsibility or external authority.
- Independent classification must distinguish genuine coupled invariants/method drift from review exhaustion. Scope envelope is not permission to skip classification, candidate authority denials, witness mapping or live-evidence custody.
- Use a parent verified finding projection outside ledgers: invariant digest, strategy ID, failed-case digest and exact reviewed target. The root budget stores only bounded digests and counters, not free text or secrets.
- At owner enrollment include a finite explicit strategy roster and revisit threshold. Repeated normalized invariant/strategy/failed-case signatures force another unused permitted strategy; candidate/plan/session/wording changes do not count as progress.
- Progress requires independently grounded invariant/counterexample closure or changed admissible method evidence, not lower finding count. Unknown or disputed diagnosis permits bounded read-only reproduction and retains diagnosis_required.
- After confirmed independent diagnosis, the parent may choose an owner-permitted repair or genuine replan; source/successor requirements and total spend persist. No unknown diagnosis or review-cap-only successor starts.
- Add a dedicated future-work admission for stopped executions, distinct from their old continuation/acceptance schema. Require fresh direct owner evidence after the stop and exact stop/finding/patch/budget bindings; consume its leaf once and create a new generalized child.
- Old consumed and pending reservations count against explicitly selected total ceilings, not extra allowances. Missing historical cost/time/start/review evidence blocks migration until verified conservative evidence is admitted; never assume zero.
- Preserve canonical stopped bytes, source HEAD, unreviewed dirty changes and required-evidence obligations. Do not retroactively mark stopped work checked, manufacture owner acceptance or rewrite old counters.
- Plan 429 is not enrolled or migrated by this implementation; its main owner completes the currently authorized regular restructure separately. calc304/eval044 likewise require their own future direct admission and complete evidence.
- Parent ownership and revocation gates apply to plan creation, scope amendment, reconstruction claims and eventual apply/publication; a child receives only exact read-only bounded authority receipts and cannot extend or reissue them.
- All direct-owner facts and receipt digests are supported-entrypoint provenance, not host approval or real-world identity attestation; unsupported external writes, permanent access and secrets retain existing deny/confirmation behavior.
- Concurrency ceilings narrow existing admitted execution only; this series introduces no new parallel group/adapter authority. Serial remains the default and unsupported concurrency refuses.
- The owner instructed: "提案の方針でプランを作成して開発を進めよ。" This approves planning and future development under the installed controls; it grants no concrete runtime budget, external model transmission exception or retrospective acceptance of stopped plan429.

## Tasks

- [ ] Reuse the checked generalized budget schema and prove independent transition classification, source acceptance custody and exact scope envelope before extending reconstruction contracts.
- [ ] Implement enrolled reconstruction/amendment and authoring bindings with parent-only claims, exact dirty-path preservation, inherited budget and requirement/evidence maps.
- [ ] Implement parent-verified finding/strategy/counterexample history, explicit finite strategy roster and switch/no-progress decisions; keep severity and final review gates unchanged.
- [ ] Implement explicit stopped-to-future-work admission with fresh supported owner source, full cumulative accounting, immutable predecessor retention and effect-bound child receipts.
- [ ] Wire supported scope/restructure/repair/worktree/runner effects to enrollment generation and root budget; preserve refusal on missing/stale proof and established task identity.
- [ ] Add offline normal, hostile, crash, migration and end-to-end fixtures that prove the entire approved feature and retain all old schema behavior.
- [ ] Run installed independent exact-target review, clear High/Medium and complete focused witnesses and unchanged authoritative suite; publish the product-changing final slice and report the whole series goal only if those witnesses pass.

## Validation Notes

- Implementation authorization source: the user instruction quoted in delegation from source thread 01a0f22a-9feb-70df-bb3e-a64d900f302c: 提案の方針でプランを作成して開発を進めよ。 This is design/development approval, not a host execution approval or a runtime policy enrollment.
- Historical unnumbered preparation used HEAD 5d16630. This numbered backlog is authored from published cf5c1d7; registration does not enroll runtime policy, migrate ledgers or start models/APIs.
- Explicit finite runtime values are required but deliberately not adopted here; implementation approval is not enrollment or host execution approval.
- Assign predecessor_plans and inherited source references only using real published/checked paths during coordinated authoring; the current input schema does not support guessed predecessor fields.
- Authoring only: owner approved the proposed development direction. Source policy/tooling remains unchanged; runtime expiry, budget values, provenance and bounded-cost profiles are not adopted or proven by registering this backlog plan. No model starts, product implementation or live stopped-task enrollment occur here.
