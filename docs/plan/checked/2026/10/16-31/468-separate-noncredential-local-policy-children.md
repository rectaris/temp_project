# Separate bounded noncredential local children from authenticated provider execution

status: checked
primary_invariant: Local deterministic policy and capability checks receive no provider authentication context, while required authenticated execution and every existing authority, refusal, validation and preservation guarantee remain intact.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - task_worktrees
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"accepted-supervisor-owned-child-probe.json, accepted-selector-setup-child-leaks.json and accepted-ruff-cli-environment-leak.json reproduce current defects using only disposable children and nonsecret inputs. Native WNOWAIT/group-before-reap is existing machinery; preserve real authentication and protocols.","kind":"existing_mechanism"}
  - {"evidence":"Existing CLI, versioned Copier delivery, inventory and early-selector mechanisms are reusable. Fresh-current success and threaded local-authorizer cases need new witnesses; the installed-native fixture baseline is an expected refusal, not successful fresh-current evidence.","kind":"existing_mechanism"}
completion_conditions:
  - Selected stdlib-only local policy/resolver children use exact sys.executable with -I -S -B and explicit bounded noncredential environments. Authenticated native/GitHub/OpenCode contexts and ordinary dependency-bearing toolchains retain their distinct startup and authentication requirements.
  - Shared supervision bounds both streams and caller deadlines, terminates the still-owned group before reaping on every exit including success, and installs no process-wide signal handlers. Publication keeps stderr hashing; completed bridge/update diagnostics and threaded boolean authorization retain their contracts.
  - The root maintained-checker bridge, native resolver/policy, OpenCode local authorizer, Copier policy checker and selected policy-check validation callers reach the shared local-child boundary; unchanged pinned parser callers remain explicitly assigned to the final maintenance plan.
  - Existing normative routing, effective owner boundaries, preserved historical policy and holdout checks remain passing without new external-effect or validation authority.
  - Ruff retains interpreter-local selection, pinned configuration, safe-fix guard and ordinary scan streaming without new scan ceilings. Child environments exclude provider/account context; only version and stdlib fix-guard probes use bounded supervision, retaining enforcement and grouped-session inputs.
  - The shared launch and native metadata-session path establish cleanup before fallible selector/reader setup; injected setup failure leaves no active owned child. Preserve native account/runtime binding, metadata protocol, no-model-turn semantics and signal-handler restoration.
  - Root and generated source inventories, update-fixture inputs and existing early-check selection include the common module and actual consumer tests; fresh and disposable updated local policy consumers preserve project-owned content.
  - The new runtime module, consumer test domain and approved conditional maintenance procedure have checked root/generated correspondence in the existing distribution validator.
completion_witness_map:
  - {"condition_sha256":"sha256:51568dd8800044b12aecfce64d22848b8afd385900c78225625aa8fd052aa55d","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:799caf413b7151dd82032ed2b3b1a292ed39ef6796169f58e4358646618de63b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:cde06daf58ce4e19be1c69594649f807fec39bbc86f535f719ff97b018d4113a","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f2fedea6369247a2977e2d355a86b0d25c717b05615506a79439a5040693adeb","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"condition_sha256":"sha256:3a32b6ecf628c0ac3d61eabc703aa4edba09852d9b41bfe30e69d74ac48814ac","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:20952894e3a12b44706708c7edd7647cf03581d3891894cd437baf8e98c5a26b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:b31e792c22af549536063d1829ace75ad1e04db4cdaafeac95a16bb5a56d734d","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:8f2ef03fe960f6389932cbf047b8b152aacc63790958b39ccd2dcebb49985d86","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/project_workflow/process_runtime.py
  - template/.project-agent-workflow/scripts/process_runtime.py
  - scripts/project_workflow/publication_preflight.py
  - template/.project-agent-workflow/scripts/publication_preflight.py
  - scripts/project_workflow/native_review_execution.py
  - template/.project-agent-workflow/scripts/native_review_execution.py
  - scripts/run-read-only-worker.py
  - template/.project-agent-workflow/scripts/run-read-only-worker.py
  - scripts/check-external-service-policy.py
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-changes.py
  - scripts/lint-project-workflow.sh
  - tests/validation_tools/process_runtime.py
  - tests/validation_tools/publication_preflight.py
  - tests/validation_tools/native_review_inputs.py
  - tests/validation_tools/external.py
  - CHANGELOG.md
  - scripts/lint-python.py
  - template/.project-agent-workflow/scripts/lint-python.py
  - tests/validation_tools/python_lint.py
  - scripts/check-root-agent-policy.py
  - references/validation.md
  - template/.project-agent-workflow/docs/agent/SPEC_VALIDATION.md.jinja
  - scripts/validate-changes.py
  - tests/validation_tools/generated.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - tests/opencode_go_helpers.py
  - tests/validation_tools/changes.py
preservation_scope:
  - none
context_files:
  - docs/plan/checked/2026/10/16-31/467-check-github-publication-prerequisites-before-implementation.md
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/native_review_inputs.py
  - scripts/plan_validation_commands.py
  - template/.project-agent-workflow/scripts/plan_validation_commands.py
  - tests/copier-update.sh
  - copier.yml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 認証不要の選択済みローカル子へ認証情報やアカウント環境を渡さず、認証を必要とする正規処理のアカウントと認証経路を維持する。
  - 実CLIと無認証の使い捨て子プロセスで、環境・起動フラグ、呼出し元ごとの出力・期限、成功時とパイプ継承時の所有プロセスグループの終了、主スレッド以外での認可判定と拒否の維持を確認する。
  - root、新規生成、使い捨て更新の対象呼出し元へ到達し、製品、設定、方針、計画履歴を保持する。未対応の別計画対象を安全扱いしない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:c235be7442a68fd79bd91ebf244479834d4257a708cb6dddcacbb9a0d5fc73ff","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:dada901894b66de62b4394c1beb14b1fcbfef4dc99e7fd0289c3438c78d29678","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:e63c18171306df6d6787f19a3860835ee46968a76993d0a28779b00986833f6d","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: ローカル検査の子プロセスから不要な認証環境を分離する。

## Decisions

- Use the explicitly owner-approved pinned-control caller-maintenance procedure; keep accepted467 and its original execution pointer, journal, canonical reviewer registry and adoption pin unchanged. No new execution ledger or fabricated formal receipt.
- Keep the completion goal local through managed publication. No remote push, PR/Issue mutation, merge, payment, account/permission changes or other-project updates.
- Extract only bounded supervision and explicit local/workflow environment primitives. Preserve authenticated routes and caller diagnostics; delete obsolete per-caller environment builders, not aliases. Replace obsolete environment mock/implementation-marker expectations with real CLI/subprocess consumer proof; do not add a Python effect analyzer or weaken normative policy.
- Do not equate this intermediate change with full application. Keep pinned validation-parser consumers, Git semantics, source loading and remaining hook/CI consumers explicitly assigned to later exact-scope implementation plans.
- Use read-only independent exact-target source reviews with actual provenance; candidate code runs only in declared offline scenarios before acceptance. Run all focused and unchanged mandatory commands in this task checkout own locked environment.
- Use exact sys.executable with -I -S -B only for the inspected stdlib-only local checker/resolver paths; preserve general native skill UI YAML admission, interpreter-local Ruff and ordinary project toolchains. Do not confuse environment filtering with startup isolation.
- Reuse existing WNOWAIT ownership-before-reap for every terminal path; guarantee only descendants remaining in the owned group. Preserve per-caller deadlines and bounded stdout/stderr/status diagnostics, publication stderr digests and thread-safe OpenCode boolean authorization without global signal handlers.
- Ruff keeps interpreter-local selection, pinned policy and normal scan streaming with no new scan ceilings. Only version and stdlib fix-guard probes use bounded supervision. Its guard child preserves PROJECT_AGENT_WORKFLOW_REQUIRE_TASK_WORKTREE, PROJECT_AGENT_WORKFLOW_SESSION_ID and CODEX_THREAD_ID exactly; provider/account variables remain excluded.

## Tasks

- [x] Extract the existing bounded process supervisor and explicit local environment; migrate every declared local-check caller, Ruff version/fix-guard probes and Ruff child environments while preserving authenticated execution and unrestricted normal Ruff scan streaming.
- [x] Prove isolated child startup, successful leader/closed-stream descendant cleanup, inherited-open-pipe timeout, completed root bridge output/status, Copier rejection detail and non-main-thread authorization through actual disposable CLI children without real credentials or external traffic.
- [x] Exercise post-launch selector-setup failure in publication and native metadata paths with actual disposable children; preserve authenticated native RPC and its distinct signal/session behavior, changing only failed acquisition cleanup there.
- [x] Remove the obsolete TypeSafe-only environment builder/prefix and its implementation-name/process-API source markers from the root policy checker. Keep every actual TypeSafe policy/refusal rule and declared validation command; replace the mock forwarding test with real CLI/subprocess credential-boundary coverage, not another source-name pin.
- [x] Register and exercise actual root/generated CLI children, source inventories, early-check selection and fresh/disposable-update preservation.
- [x] Maintain the source-evidenced audit with explicit unchanged reasons and remaining plan ownership; retain failures and original history.
- [x] Update root and generated Ruff guidance that currently promises retention of every other caller environment setting. Document the actual noncredential environment and preserved toolchain, safe-fix/session and ordinary scan contracts; do not leave a contradictory policy promise.
- [x] Obtain exact-final-diff independent clearance, run every declared focused and unchanged authoritative command, commit accepted product, complete/archive and managed-publish with task checkout/branch absent.

## Validation Notes

- Owner-approved caller maintenance policy was independently cleared, fully validated and managed-published as9d896c503b5a7e74e82069c68b505ddef2970627. Original owner reply: 限定した保守手順を承認する; follow-up: 許可を求めず自律的に進めて良い。 Exact proposals and original failed policy validation remain in retained local evidence.
- Existing mount-fixture prerequisite was independently repaired in one root-only test file and fully validated/published as349690457f41eef65dd2a871eb599923ed0f4d63; no production mount check, adoption pin or old execution history changed.
- Accepted467 cumulative observations remain formal_reviews43,review_requests49,corrections35,diagnosis3,reconstructions2 with unknown historical consumption. New generic read-only source reviews are recorded separately with named-profile/provider execution unobserved; fabricate no legacy receipt or execution ledger.
- The source-evidenced audit remains a required authored/reviewed artifact and whole-task obligation, not a claim that runtime tests prove human caller classification. Only executable runtime/distribution/policy predicates appear as command-bound plan completion conditions. The generated maintained policy checker has no root-style delegated bridge; its unchanged purpose is explicitly distinct.
- Admission source review found3Medium declaration gaps: successful-exit group cleanup, explicit local Python startup isolation, and caller stream/deadline/thread semantics. The revision makes each explicit; original observations and a failed pidfd-based probe remain retained. A corrected adopted-child probe observed the accepted success-exit leak and killed/reaped its child.
- Parent correction: ruff_environment currently copies all non-RUFF variables (lint-python.py:81-109,159-176,202), so correct interpreter-local selection does not establish credential isolation. v4 adds the mirrored linter and its existing test domain. The two v3 declaration clearances apply to their reviewed27-path subset, not this added3-path delta or future implementation; parent verified the delta directly and final exact-code independent review remains mandatory.
- Supplementary complete source census retained raw reports for66Python test files, five shell test files,68passive fixtures and35production shell/header sources, plus remaining Python local families. Parent joined shell/Python edges; intentional package setup, arbitrary product validation and configured authenticated transports remain distinct from auth-free leaves. UV cache-query HOME/XDG_CACHE_HOME behavior was observed with the selected Linux uv and no credential environment; no scratch cache was created.
- Exported-reference fallback found scripts/check-root-agent-policy.py:2127,2142 pins subprocess.run and env=maintained_checker_environment(), while external.py:708-732 mocks forwarding of every unrelated parent variable. LSP references are unsupported by the available Ruff server (previous -32601); explicit repository symbol search and source reads bind these consumers. p30 admits removing obsolete implementation markers rather than retaining an alias or repinning a new implementation name. The checker is root-project-specific with no generic template counterpart; normative TypeSafe restrictions and all formal commands remain intact.
- Parent verified additional ownership gaps requiring later exact-scope cutover: runner bounded helper1166-1284, evaluation helper314-438 and OpenCode probe1025-1094/client1379-1449 can reap before group cleanup and initialize readers before cleanup guards. Their combined/per-stream/truncation/cancellation protocols differ and must remain; reuse the narrow unreaped-owner primitive, not one uniform collector. UV sync already catches BaseException; retain it and fix only wait/reap ownership if needed. Guardian1417-1482 intentionally persists after valid readiness but lacks complete failure-path teardown. None is waived as different purpose.
- Parent found two affected Ruff contract documents after initial provisional rendering: references/validation.md:60-70 and generated SPEC_VALIDATION.md.jinja:77-84 promise unrelated caller environment retention. Add both exact paths before implementation; preserve requirement, acceptance and witness digests and original468 identity/history.
- The v9 pure builder refused one33-entry requirement (32-entry bound); no repository write occurred. v10 retains all33 paths and the same468 identity/condition/acceptance digests, partitions existing child-runtime and delivery subrequirements through the unchanged checked builder, and keeps that refused input as evidence.
- Accepted scoped product commit: 5340837346a983707610cc4548b967557d03945b. The staged patch exactly matched reviewed sha256:9d4533ec2b6f501a974e241a2272dba4de968432cb2a020b8ced9682cc3e3ff8; all33 declared file bytes/modes stayed unchanged through focused checks, independent review and authoritative validation. Only30 product files changed. The original source/policy/history and3 intentionally unchanged test files remain distinct from the changed scope.
- Independent read-only source review: Plan468RuntimeCodeReview and Plan468ConsumerCodeReview both found no High/Medium or actionable Low in their non-overlapping slices. The consumer addendum explicitly confirms the root policy-checker marker deletion preserves substantive TypeSafe/refusal/holdout enforcement. Parent checked exact file/patch bindings and accepted these source assessments; the deep_review native-profile resolution had process_started:false and proves no named-profile/provider execution. No original-ledger receipt, reviewer admission, controller adoption or old finding clearance was created.
- Declared focused commands, executed unchanged through uv run --locked in this task checkout own .venv: python3 tests/test-validation-tools.py passed589 tests, output sha256:9f291db54eb1b51a63aeba5550961b0fb0f24b4cef24ebad5cc3eaa109aa5c31; python3 scripts/check-root-agent-policy.py --include-holdout passed, sha256:2fe65eda9247b161b9452ca87e7fe302cc375d2528db5a8ea4014e4cabfcf550; python3 scripts/check-copier-template.py passed, sha256:cda00fe8e60651d79f439b56526fcb8b5c783f002912346267f1d1212389d5b3.
- After independent source clearance, the unchanged authoritative commands passed through uv run --locked in the same task environment: scripts/lint-project-workflow.sh, output sha256:99cc12290f9860d57cef435d812ab0abffba72a177ebbc0b8edbdcaf74bd1c8e; tests/smoke.sh, output sha256:13a706d330a3fe238ed5e4532cb69048c6f985c9bdad28fc92d3e0e454e12d2e. Explicit nonsecret test context used own task tools and private HOME; deliberate fixture environments were overlaid afterward. No borrowed checkout environment was selected.
- Additional real-consumer diagnostics passed27 new/runtime/Ruff cases and20 existing root/flat read-only CLI cases. Actual root policy CLI succeeded with no Git/auth tools on PATH; actual task-bound Ruff safe fix returned0 without changing the selected source; root and flat publication probes observed same-group descendant termination and fixture reaping. The existing native copy lists need no runtime because native resolution returns before authorizer construction. Fresh/current and disposable-update consumers ran real Copier and installed tools, without repairing installed files, and preserved project-owned product/config/policy/history bytes.
- Actual --early --all --print-only --json selected existing distribution/update, validation-tool, sandboxed-worker and syntax/Ruff checks. It left its9 uncovered paths explicit, ran no selected checks and retained both authoritative commands with status still_required. It replaced no focused, formal or independent gate.
- Review-patch acquisition stopped on two outside-scope name-only hook observations. Bounded read-only diagnosis found exact HEAD bytes and0755 modes, no actual hook patch and no outside-scope staged change. Preserve that stop and stat-only evidence; no hook restoration/staging, index refresh, scope expansion or old native/controller gate clearance occurred. Manager normalization is source-observed; attributing these particular ctimes to it remains inference.
- Raw captures, exact command/target digests, reviews and parent decisions remain private under .agent-artifacts/process-boundary-468 and are to be retained by managed retirement. The first probe's actual_provider_calls:0 was an intent constant, not a measurement; its original bytes and interpretation correction are retained. No measured provider-call count or runtime profile is claimed.
- Checklist closure follows accepted467's unpublished parent lifecycle transaction. This product is locally accepted; archive/publication assertions become effective only after the unchanged complete/finalize/managed-publish path succeeds and checkout/branch absence is observed. No completion report is authorized before that result. The full caller-remediation task continues through every remaining N/U in docs/agent/audits/2026-10-19-process-boundaries.md; this plan does not adopt controls or authorize remote effects.
