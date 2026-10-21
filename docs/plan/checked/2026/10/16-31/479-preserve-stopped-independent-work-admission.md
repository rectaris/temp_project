# Admit independent approved work while preserving stopped execution originals

status: checked
primary_invariant: An independent execution never resumes, clears, replaces or loses a retained stopped source; only exact approved new work gains supported authority while original evidence, findings, observations and unknowns remain verifiable.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"An actual installed-CLI offline fixture with an active predecessor and a distinct sole published runnable plan refused the final unfinished-execution gate; state/journal/registry/pointer stayed byte-identical and no new state or journal was created. No provider or source Plan478 operation ran.","kind":"reproduced_defect"}
  - {"evidence":"Existing init, prior_execution, necessity_prior_states, canonical registry, context/product gates and current-work already own execution ancestry, exact source policy, cumulative observations and restoration. Extend these consumers rather than introduce a second ledger/controller.","kind":"existing_mechanism"}
  - {"evidence":"Existing lifecycle verification accepts requirement-preserving backlog disposition, whereas the retained contract disallows in_progress-to-deferred. The named policy first-installation procedure supports a normally checked deferred maintenance plan and unpublished completion/archive without changing the held plan.","kind":"existing_mechanism"}
  - {"evidence":"Two independent exact-policy SDK assessments found no High/Medium; lifecycle inspection verified deferred task custody and ordinary complete/finalize before publication without requiring the held source to change. Candidate control remains offline and operational adoption is separate.","kind":"existing_mechanism"}
  - {"evidence":"Policy-only commit 3e54de64df871f793d8e8787317e1871eeb89124 was independently assessed with no findings, passed own locked lint/smoke, and was managed-published to dev with its task worktree/branch removed. It authorizes only this named offline first installation, not source resumption or operational adoption.","kind":"existing_mechanism"}
  - {"evidence":"The retained nine-case offline diagnostic exited1 against patchfd3d2bfa; a disposable source-fsmonitor marker traced the existing enrollment query to parallel-plan-state._git_path_set ls-files twice. Independent source assessment confirmed no safe-reader parameter exists. Add only that paired dependency to harden the real path without skipping membership.","kind":"reproduced_defect"}
  - {"evidence":"On targeta1ee9bb9, independent review traced historical promotion verification to reconstruction Git probes. In the existing preserved-product activation fixture, read-only verify_repository_contracts invoked the configured fsmonitor for plain git diff --quiet and --cached. No actual478/provider operation ran.","kind":"reproduced_defect"}
completion_conditions:
  - Existing serial CLI admission accepts only an explicitly evidenced, separately approved independent plan while retaining the exact unfinished source genesis, leaf, task custody and candidate; stale identity, policy/safety drift, substituted originals and unsupported pending effects refuse before execution effects.
  - Every admitted history link preserves the original state/journal, canonical reviewer registry and cumulative known observations with unknown effects explicit; changed controller adoption is permitted only as the separately adopted compatible descendant, never retroactive source acceptance.
  - Effect-facing gates reject the retained source as runnable product authority, including explicit old-state selection or stale pointer, and retain its unresolved findings; new work never supplies correction, review clearance, source acceptance or source resumption.
  - Actual current-work restores the independent requirement and retained unfinished source separately after a new session/managed checkout, including original evidence references, outstanding findings, stop scope, consumption and unknowns without an inferred refusal release.
  - The paired existing controller and policy/orchestration guidance remain aligned under the unchanged registered-source and generated-template checks; add no new generic ledger, controller, or validation-authority relaxation.
  - Root, freshly generated and actual Copier-updated CLI consumers enforce the same independent-admission and refusal conditions while preserving project-owned product, policy, configuration, plan history and validation; generated seeds inherit no owner authority or operational controller adoption.
completion_witness_map:
  - {"condition_sha256":"sha256:0c5ecee7d34e91fa807dadaaf96b7f516fdf617d7d044f703bad391c63bf77d2","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:6af028b2121fb5e8d9bccd134a25a8471dc206a122fce482ffccfeb0f5c62ec7","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:cdb99c452553b8c6ac3995f61e75d94ca6d1e713dc7d7047b37efe678aafc311","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:41e0a0515f80ab05624a1e750d2bcfa21b99f2be1005aebe1eec4471bf4dc632","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:5dd32547b0ca1e3b9bfef7f432c9c6c12adca48c1fb4f1b8f1f11734e607519e","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:caad385d77d4350a834a9d0099de3c3a485bcce8a7b056bb1bc50159cc74455c","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - CHANGELOG.md
  - scripts/parallel-plan-state.py
  - template/.project-agent-workflow/scripts/parallel-plan-state.py
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/project_workflow/worktree_guard.py
  - scripts/complete-plan.sh
  - scripts/finalize-active-plan.sh
  - references/validation.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - An operator can admit independently approved work through the existing serial path with exact bound source and new-plan evidence, while every old source byte, finding, observation and unknown remains preserved and no original operation is retried or accepted.
  - Existing effect-facing gates and current-work retain the old stop and unresolved findings across task/session changes, refuse stale or substituted authority and forbidden source resumption, and expose actual cumulative observations without a new ledger or reset.
  - Real root, generated and Copier-updated consumers provide the same checked independent-work path with unchanged independent-review, mandatory-validation, external-effect and separately reserved adoption boundaries.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:e1b67301a0e95eb2b83a17d4d3a35d9b150754a5373536ccd3ffdfa6cd29dc21","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:cccd0f1bcb1aef80d9da9cae5d25c3ba352517285fe1002779b63b60f6c45616","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:4d8e481efe920dc9233ea04e063e8d88e546173a7318d3a87cd65f638413d519","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 停止原本を保持して独立作業を正規に開始する

## Decisions

- Use only the separately owner-authorized named parent-owned first installation in published policy 3e54de64df871f793d8e8787317e1871eeb89124. Before publication keep this normally checked plan and its active-index row deferred with the explicit bootstrap reason; initialize no replacement execution or reviewer registry.
- Use actual parent-owned local evidence, exact independent SDK source assessments with unobserved properties explicit, and unchanged required checks. Do not claim native profile, formal receipt, provider identity or confinement not established.
- Extend existing init/preparation, prior_execution ancestry, gates and current-work with bounded evidence; default admission and all source obligations stay unchanged without it. Keep candidate control confined to declared offline fixtures.
- Preserve actual Plan478 source checkout, plan, candidate, original state/journal/pointer/registry, High/Medium, consumption and unknown effects unchanged throughout this installation. No source correction, review, acceptance, publication, real transition or service call is authorized.
- Keep product acceptance, checked archival, managed local publication and separately reserved exact-version operational adoption distinct. The current controller adoption pin is outside write_scope; no push, App/runner installation, credentials, payment or comparison inference.

## Tasks

- [x] Bind published named policy authority, exact source and declared scope, initial held-original hashes and candidate digest, owner instruction and actual effects before product writes.
- [x] Implement explicit independent admission and retained transition verification in the existing paired controller without replacing source execution or relaxing default and actual pending-effect gates.
- [x] Preserve compatible policy ancestry, canonical registry and known cumulative observations; enforce non-runnable retained-source authority and expose original stop/findings/unknowns through existing current-work.
- [x] Exercise actual normal/refusal root/generated CLI and authoring/lifecycle consumers in disposable fixtures with source-shaped conditions and no real provider/source operation. Add actual updated installation coverage through the existing Copier update test invocation.
- [x] Align root/template guidance and document actual behavior. Obtain exact final independent clearing assessment; run all focused and unchanged mandatory checks in this task worktree own locked environment.
- [x] Accept and commit only that exact cleared target; complete/archive in one unpublished lifecycle transaction and managed-publish with worktree/branch retirement, leaving operational adoption and source stop unchanged.

## Validation Notes

- Owner selected verbatim 限定的な切替経路の整合を追加する for the retained exact proposal in .agent-artifacts/retired-tasks/direct-preserve-stopped-independent-admission-policy/independent-admission/owner-context.json; provider message identity/time not_observed. Accepted mirrored policy commit 3e54de64df871f793d8e8787317e1871eeb89124 binds this named first installation. The current controller pin60761972217e4aa8686213d2fa00bef02d474fe6 remains unchanged; the source stop is not released.
- Known smoke BrokenPipe display remains a separate retained audit observation. Do not weaken, delete or skip its existing checks or add that whole audit as a new universal prerequisite.
- Policy-only evidence retained its exact diff6eb125362d37a5e4dc8321f841be4ac9c82b04c6b315721e24f6f10e00875fdd, two independent SDK assessments, own locked lint exit0 and smoke exit0, unchanged six held originals and source candidatecba2bf824cf42c78db65ed789e9192daf89bad702d3620a81a300be9411206eb. These are prerequisite policy facts, not validation or acceptance of this new product.
- Same479 checked scope amendment after confirmed offline diagnostic: add only root/template parallel-plan-state.py before those product edits. Preserve the identical requirement, primary invariant, six completion conditions/digests, three acceptance items/digests, witness mappings, commands, source stop and separately reserved adoption. Retain failed targetfd3d2bfa, exit1, actual independent diagnosis and unknown original task-dirty paths; no new plan ID, execution, registry, source operation or reset.
- Same479 second checked dependency amendment adds only paired restructure-plan.py before those writes. The existing historical snapshot now reaches published promotion/activation verification; protect its actual Git metadata readers, including direct probes, without changing contract semantics, clone/write paths, requirements, invariant, six conditions, three acceptance digests/maps, commands, original stops or adoption. Retain a1ee9bb9 and its unresolved Medium plus the bounded activation callback reproduction; no new ID, execution, registry or review reset.
- Main accepted product commit f917cd28f5c6d7bc95dcf2efa8905780fdc3a1c5, exact thirteen-path patch18f9adb85bade48a5c977cf2a7c56a399b8af99f848d71ef90c3050b21bb2a84 against published scope13 base6d25ee7f1340e402ad7b8c41bc4d5e0b43feb0cd. Independent safety and consumer SDK source assessments each cleared that exact target with no unresolved High/Medium. Native profile, formal review receipt, confinement, actual model-request/session totals and billed cost were not observed or claimed.
- Exact-target focused commands all exited0 in this task worktree through uv run --locked: python3 tests/test-plan-execution-state.py passed396 cases in1405.860s; python3 scripts/check-copier-template.py passed; tests/copier-update.sh --require-copier passed, including three actual updated-consumer cases in66.973s. Full focused invocation wall1703.14s. Root, generated and real updated inputs were exercised without transferring prior-target success.
- Exact-target mandatory scripts/lint-project-workflow.sh and tests/smoke.sh both exited0 in the same own locked environment, combined wall1268.46s; validation-tools629 cases passed. Expected-negative fixture diagnostics and private fixture environment warnings were retained. No BrokenPipe traceback appeared in this run; the previously recorded BrokenPipe is neither fixed nor cleared.
- Actual disposable CLI smoke observed init/current-work exit0, independent requirement restored separately from retained High/Medium, observed formal review1 plus explicit unknown consumption, and old-state recover-state exit1 with protected originals unchanged. Supported historical activation verified without fsmonitor callbacks; ordinary and literal-unspecified clean-filter candidates refused without executing their configured commands. These are real offline CLI observations, not actual Plan478 transition, service, model-comparison or production-use evidence.
- Retain all failed targets, diagnostics, reviewer findings, counterexamples and corrections. These included fixture physical-root/bytecode/source-ref mistakes, source-task substitution, ineffective fresh-context control, reachable activation Git callbacks, and Git attribute sentinel ambiguity. The raw-template installed-scripts diagnostic failed on a missing rendered spec-index.yaml and was independently confirmed as an invocation prerequisite error; no fallback or validation weakening was added. Actual Copier-updated validation subsequently passed.
- All six actual held state/journal/pointer/registry/plan/index originals matched saved SHA-256, byte count, device, inode and mode at product acceptance. A bounded filter-preflighted raw local read also verified unchanged original candidatecba2bf824cf42c78db65ed789e9192daf89bad702d3620a81a300be9411206eb. No original custody renewal, source CLI mutation, source review, correction, acceptance, publication or provider operation occurred.
- The denied request's provider, ID, time, exact stage and target remain unidentified from selected saved records; preserve the actual service stop rather than infer release from another completed review. A minimal local inquiry draft excludes raw private logs, source and credentials and remains unsent. No resend, reproduction, rephrasing, split request or alternate-route attempt was used for that denied operation.
- This is the named installation's one unpublished lifecycle transaction under3e54de64: temporarily activate479 only as existing complete/finalize require, archive it before publication, and leave every other row and stopped original unchanged. Checked bytes are provisional until the managed publisher accepts this task's exact completion tip and removes its bound worktree/branch; this note is not a publication receipt.
- Operational adoption remains separately owner-reserved for the exact accepted control version and independent application scope. Pin60761972217e4aa8686213d2fa00bef02d474fe6 remains unchanged. No remote push, GitHub write, release, App/runner setup, credential/payment change or comparison inference occurred. Issue40 formal revision, Issue23 writable operation and Issue14/15 live comparison remain unmet; Plan447's accepted read-only work was not reimplemented.
- Issue17 observations include actual fixture rework, source-reader corrections, same-ID dependency amendments and locked validation runs. Human minutes, approval-wait duration, billing and a comparable productivity baseline are unobserved; neither plan/review counts nor these synthetic/offline successes demonstrate reduced development burden. Existing template-feedback tooling prepared a local draft only; no feedback record or external issue was published.
