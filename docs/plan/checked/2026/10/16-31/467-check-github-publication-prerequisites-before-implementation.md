# Check GitHub publication prerequisites before implementation and recheck exact targets before publication

status: checked
primary_invariant: Only fresh authorized read-only observations and actual disposable checks describe the exact selected target and declared prerequisites; a local goal has no network dependency, and no observation or prior local acceptance grants publication authority, adapted-target acceptance or permission to change history.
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
  - {"evidence":"Accepted and managed-published466 is 4f11326b410f7ceeacee26a01a4b9d70c3230c0f. Authenticated Issue38 remains open and unchanged since2026-10-15T09:12:34Z with the six acceptance texts retained verbatim. Existing ordinary GitHub read policy and /usr/bin/gh2.46.0 use the same configured account; no external write is authorized.","kind":"existing_mechanism"}
  - {"evidence":"Actual isolated regular/binary git cases recorded in actual-selected-patch-feasibility.json: the exact same selected patch applied with exit0 while required-config.txt was absent, and changed preimage returned exit1. A real temporary ref moved between distinct commits. No original repository/history or network state changed.","kind":"existing_mechanism"}
  - {"evidence":"Actual paginated GitHub matching-ref read resolved refs/heads/main to f3af4e188eb20cecb93eb85e0c68b5c4947aaab5. Immutable commit/tree metadata was untruncated; README.md was a regular mode100644 blob, size13212. The commit exists locally; no fetch or remote write occurred. These protocol observations are not publication target selection or authority.","kind":"existing_mechanism"}
  - {"evidence":"Actual bounded PR #26 metadata supplies exact base/head repository/ref/SHA without establishing a responsible exclusive writer. Existing worktree_guard.find_binding returned verified task owner issue38-orchestrator-20261019 without lease or network mutation; use this existing reader rather than a new owner registry.","kind":"existing_mechanism"}
completion_conditions:
  - An explicit per-task local versus GitHub completion goal distinguishes required startup facts and missing prerequisites before implementation without creating a persistent generation setting.
  - Exact source commits and selected paths produce a bounded regular/binary artifact; declared required blobs and actual disposable git apply --check results remain separate, including an applying patch with an absent unselected dependency and a failing changed preimage.
  - Prepublication recheck uses fresh authorized exact repository/base/head/PR observations, compares the original observations and current artifact/task actor, and reports changes, missing/truncated evidence and changes during the check without cached-success fallback.
  - Selected artifacts exclude unrelated history, and read-only/disposable checks leave original source refs, product bytes and remote state unchanged; no push, force, PR, merge, release or account/configuration mutation is implemented.
  - A changed publication artifact or base remains a separately reviewed and validated target; captured metadata, source acceptance and task ownership never grant publication, adapted-target acceptance or remote-writer exclusivity.
  - The real local-goal CLI completes before Git, credential resolution, provider metadata and heavy checks, including outside a repository with unavailable network tools.
  - Mirrored runtime entrypoints/modules and existing inventory registrations reach actual fresh-generated and disposable updated consumers without losing project-owned assets or validation behavior.
  - Root and generated operational/skill guidance preserves existing ownership, external-effect, accepted-review and mandatory-validation policy, with holdout and alignment checks unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:0a08bd2c0cd3100d0ef80623ebbd6f31d8a220a32ce7cf79ebe1d8d2c20e72b5","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:eeaac39362a39105f73ea0a433d80230cdbb72439e8e7306c4ff39cbc9d4e138","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:3653b1375c63962b1ee6809343202780d05845a58be602c7e57c44af70963300","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:0dce8d29d94b802133477c62ae196148d60ad0e77837fc026433e39abcb81544","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:7838e3af73c0ddbf686ea2c1694dcf4a75010d25a450514ff68f8feb62d3b84e","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:b4bc3f92f9b4d4c7eb0b4ad41f6575d853d57634b20f8e4e3f1a5e94a8458dda","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:50f9a1b39015cf1f287ea1799ef49c01208b8bbb6290d12432c6bbf0ffc516e6","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:96c3513ed0cbf9406d1da8ec364ea14df3f8f71d553f6d659b033b75f7b896d3","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
write_scope:
  - scripts/check-publication-preflight.py
  - template/.project-agent-workflow/scripts/check-publication-preflight.py
  - scripts/project_workflow/publication_preflight.py
  - template/.project-agent-workflow/scripts/publication_preflight.py
  - tests/validation_tools/publication_preflight.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/plan-execution-state.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/check-external-service-policy.py
  - template/.project-agent-workflow/scripts/check-external-service-policy.py
  - scripts/verify-downstream-baselines.py
  - scripts/validate-changes.py
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - tests/copier-update.sh
  - tests/validation_tools/support.py
  - copier.yml
  - template/.project-agent-workflow/ownership.yaml
  - docs/plan/checked/2026/10/16-31/465-derive-advisory-scope-from-existing-registrations.md
  - docs/plan/checked/2026/10/16-31/466-connect-native-review-dispatch-and-evidence-intake.md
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
  - python3 scripts/check-copier-template.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - ローカル完成とremote反映の目標を区別し、後者の前提不足を実装前に示せる。
  - 当時のIssue31の分離失敗または同型の安全な例で、不足する依存と実際の適用結果を説明できる。
  - remote状態の変化を公開前に検出し、古いbase／headへ無条件に公開しない。
  - 無関係な過去commitの一括push、force push、他者変更の上書き、検証省略で解消しない。
  - 適応版の検証と権限を元のローカル受入から独立させ、既存履歴を書き換えない。
  - ローカルのみの作業へ不要なネットワーク依存や重い試験を課さない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:353b7e2325ed147e4310cf473ab61e67a004701a2b28c3e4ba42dbd93c410b6c","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:642e1efa61fa4d35c9e925f8b2f52761b5df336f07f185714a3187cf13ebf15d","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:5401d009f1c150d00847c33b9823a4aced1cb88230a90268f296fce33767b273","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:4a17acdb229c380f9cec52739be41ca896589737283970d7a9d8f2d343fbad73","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:e6eafd5ef9081ad2cb0239a4ca8d68a9b65f0d20e57467e0880f9a1002dc4aab","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:5f8b65e5310092ed3c7113a5a26bd1a8686051ab8f09101ac70f8c1685208af3","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: GitHub反映の開始前提と公開直前の対象を、ローカル完成と区別して照合する。

## Decisions

- Implement Tier2 serial parent-direct under adopted necessity-1 and unchanged controller60761972217e4aa8686213d2fa00bef02d474fe6. Retain accepted464/465/466, the original canonical reviewer registry, actual consumption, unknowns, stopped runs and every unresolved finding. No writable helper, second ledger or authority change.
- Keep this task local through managed publish. Add an explicit task-goal-aware read-only CLI/common module; local mode exits before repository/provider/heavy work. Do not add persistent Copier questions or migrate old plan schemas.
- For GitHub goals, reuse existing ordinary external-service policy and the same configured GitHub CLI account. Read exact repository/base/head/full refs/commits and optional exact PR metadata with complete pagination and explicit truncated/missing/refused outcomes; never switch account/backend, mutate authentication, fetch into live checkout or issue a remote write.
- Derive only the selected immutable source-pair/path artifact. Compare declared required source-head blobs and selected base preimages with captured remote base objects separately from real disposable git apply --check. Preserve absent future artifacts/planned paths and unknown semantic dependency coverage rather than claiming success.
- Before publication, freshly compare exact base/head/PR, artifact/dependencies and current existing task owner with startup observations. Changes and unavailable evidence cannot reuse cached success or local acceptance. Adaptation and independently publishing prerequisites remain alternatives requiring their own existing acceptance and authority.
- Read the verified current task actor through existing worktree_guard.find_binding and report GitHub head repository ownership separately. Neither proves exclusive remote-writer assignment or external-effect authority; the parent uses existing owner/publication rules and keeps unknowns explicit.
- Mirror thin runtime tools and operational/skill guidance through existing inventories. Prove real local/remote/disposable behavior plus exact-source fresh/update consumers; obtain genuine exact-final-target independent native review and then all declared focused and unchanged mandatory validation in the task worktree own uv run --locked environment.

## Tasks

- [x] Implement mirrored goal-aware startup and fresh prepublication read-only CLI/module using existing task ownership, external policy and bounded immutable Git data without new authority or history mutation.
- [x] Prove actual missing-dependency/apply/ref-movement and local-no-network behavior, preserve unknown future artifacts and ownership, add consumer-visible regression cases and exercise exact-source fresh and disposable updated consumers.
- [x] Obtain genuine exact-final-target native independent review through the original canonical registry, then run every declared focused and unchanged mandatory command in this task worktree own locked environment.
- [x] Record all six original acceptance outcomes, commit the exact accepted scope, complete/archive and managed-publish locally with the task checkout and branch removed; preserve remaining authorized obligations without external publication.

## Validation Notes

- Authority is the current owner directive to continue the original sequence after accepted and locally published464/465/466. Issue creation is not authorization; no push, PR, merge, release, account/permission change, purchase or public link change is authorized.
- The six Issue38 acceptance texts are retained verbatim. Historical Issue31 base/apply failure and Plan454 wording remain history, not current remote state, a stop reset or permission. #40 is not a prerequisite; its remaining obligations and old deferred plans remain intact.
- The advisory referent contract and source-faithful numbered decision audit are outside active plan under .agent-artifacts; explicit unknowns cover historical-artifact current status, semantic dependency completeness and future remote-writer authority.
- Current-work for original accepted466 reports no hold and select_next_authorized_requirement. Preserve known cumulative formal_reviews37/review_requests42/corrections30/diagnosis3/reconstructions2 and unknown historical consumption using ordinary next-plan admission and the original Issue31 reviewer registry, never reinitialization.
- Parent-created authoring input, audit and validation captures were created owned0600; observed uid1000 and single-link regular files. Initial parent-only probe/contract/input errors remain preserved and are not product formal validation, native model consumption or evidence for bypassing a stop. Same-account GitHub metadata reads were exact-context authorized; credential bodies were neither printed nor persisted.
- Before any disposable Copier before/after migration, read the entire applicable validation-witness guardian in references/orchestration.md. Do not modify protected ownership, configuration or validation authority merely because advisory scope candidates suggest them.
- Authoring input, audit, current issue/metadata and probe evidence will be retained under .agent-artifacts/retired-tasks/direct-issue38-publication-preflight-author-20261019/ after managed author publication. Implement only the published plan; authoring probes/validation are not formal product witnesses.
- Authoring-only validation in this task worktree's own `.venv` passed unchanged `uv run --locked scripts/lint-project-workflow.sh` in922.753s and `uv run --locked tests/smoke.sh` in143.019s. The new plan/index pair was staged coherently before either command. Captures bind input `sha256:f8187d994229a1abc4902f3bcfed7c1c23e7791b4a32ddddb9fba21f8f966103`; only these Validation Notes changed afterward. No product implementation, independent product review or formal product validation has run before plan publication.
- Additional authoring probes observed a successful empty exact matching-ref result for an uncreated head, real line-wrapped GitHub base64 decoding with verified blob header/hash and size13212, and trusted local `git cat-file --batch` distinguishing the present blob from a successful explicit missing-object header. Raw blob bodies were neither printed nor persisted; these observations grant no publication or acceptance authority.
- The advisory naming CLI's local working contract was observed mode0664; its ordinary writer uses `Path.write_text` without an explicit creation mode. Preserve original bytes and mode, bound in the private permission observation; do not chmod, copy or admit it as canonical private evidence, independent review or acceptance. Fresh working contracts use child-only umask077 before first creation. The owned0600 source audit and checked authoring declaration remain distinct from this unsuitable advisory original.
- Advisory scope candidates were reviewed: existing broad managed ownership already covers the new runtime paths; discovery/metadata/ownership suggestions do not require unrelated edits. Effective executable registration and dynamic consumers remain unknown until the declared actual fresh/update consumer proof. No Copier question, ownership fingerprint, protected validator authority or adopted controller is changed.

- Product commit `a3a3ec156a8a710ee7215b994806a4efb8b7b2ab` was accepted through the original execution ledger against exact reviewed target `sha256:1ef84b4e08ddadb68d8f5d65346b336c1b63a0750f8276fa5c8a37a74c841187`; all fourteen product paths and every original acceptance/safety condition remain in scope.
- Execution `issue38-publication-preflight-467-20261019` retains genesis `sha256:d1fedfb6b44b0b56d1c0e9a17d97b6dde90570af222e51d83d70e713325f1d2e`, the original Issue31 canonical reviewer registry, six actual formal reviews, seven observed requests and five completed corrections, with earlier failures/findings and unknown historical consumption preserved.
- Latest exact-target independent native review is `REVIEW-VERDICT: none`, admitted from `.agent-logs/issue38-review-467-20261019-v6/manifest.json` through the original registry and controller; earlier High/Medium findings were not erased or reclassified as service refusals.
- Parent-owned focused validation passed in this task worktree through `uv run --locked`: `python3 tests/test-validation-tools.py` (319.974s), `python3 scripts/check-copier-template.py` (50.370s), and `python3 scripts/check-root-agent-policy.py --include-holdout` (2.090s).
- The unchanged authoritative commands passed through the same own locked environment: `scripts/lint-project-workflow.sh` (925.069s) and `tests/smoke.sh` (143.085s); both complete captures bind the same execution genesis and reviewed target in the original external execution directory.
- Acceptance1: local CLI exits before Git/authentication/provider work; the GitHub goal separately requires declared exact targets, independently established context and current task custody, and exposes missing prerequisites without creating generation settings.
- Acceptance2: real disposable regular/binary Git cases distinguish an applying selected patch with an absent unselected dependency from changed-preimage failure; ancestor collisions, unavailable future artifacts and semantic dependency unknowns remain explicit rather than rewriting historical Issue31 outcomes.
- Acceptance3: actual production root/generated CLI and GitHub parsing/policy/custody paths run through credential-free local subprocess fixtures; successful startup, changed-base recheck, wrong account, denied read, ambiguous ref frames and truncated trees exercise fresh observations and prevent stale-success reuse.
- Acceptance4: selected artifacts exclude unrelated paths/history; source refs/index/product bytes stay unchanged, object reads prohibit implicit Git lazy fetch, and this feature implements no push, force, PR, merge, release, account or permission mutation.
- Acceptance5: previous captures must be original private stable successful startup records; artifact, base, actor or context changes block reuse, while task custody/push capability never accept an adapted product or grant an exclusive remote writer or publication authority.
- Acceptance6: actual local CLI smoke runs outside Git with unavailable tools and no authentication home, including a legitimate root checkout named `.project-agent-workflow`; current-source fresh and updated installations preserve project-owned policy/configuration/history, exact installed bytes and original product output `30`.
- Current diagnostics include twenty-six passing offline consumer cases, eight selected early checks and actual fresh/update preservation; these remain distinct from the formal focused/authoritative witnesses above.
- Root/template bootstrap uses isolated canonical source, rejects competing layouts/symlinks and preserves safe policy children; existing guard reads now run in an isolated bounded noncredential child with trusted Git selection, without changing shared guard/control authority.
- The owner-reported past cyber refusal remains separate from the development ledger; no refused request, Python-shadow/promisor experiment or real-credential reproduction was repeated, and no model/account fallback, credential/private-data review payload or remote publication was authorized.
- Parent-added offline mode initially prevented a pre-formal Copier diagnostic from filling its deliberately new dependency cache; that local failure and cause remain preserved, and the unchanged checks passed in the normal project environment without modifying tests, lockfiles or provider/account settings.
- Native named-profile execution and provider-resolved model remain `not_observed`; source-review receipts verify the actual retained fresh session, tools and verdict, not stronger runtime or provider guarantees.
- Completion checkboxes form one unpublished local lifecycle transaction after committed product acceptance; managed local publication and exact task checkout/branch removal are established only by the manager's terminal publication record, not by these notes or any external write.
