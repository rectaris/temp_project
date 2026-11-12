# Add separate CLI-version-bound reviewer replication inputs without rewriting prior definitions or authorizing live effects

status: in_progress
primary_invariant: A separately identified reviewer experiment freezes the observed CLI version without mutating original definitions, model/reasoning/task/environment/history or granting real-provider, credential, account, payment or privilege authority.
task_types:
  - harness_evaluation
  - planning_docs
  - user_communication
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Original completed native9 metadata observes CLI0.164.0 at approved executable b93f6811; both current evaluation definitions still declare0.157.1. Existing guide requires matching actual/declaration versions. This is input correspondence, not a product defect or a new runtime installation.","kind":"reproduced_defect"}
  - {"evidence":"Owned temporary input prototype completed actual resolve/run/verify/normal compare/selected compare with existing fake CLI0.164.0 and real Bubblewrap. All4 balanced cells pass with observed read/result, original aggregate unchanged and all original fixture definitions byte-unchanged. No real credentials/provider.","kind":"bounded_prototype"}
  - {"evidence":"Copy the existing two configuration schemas changing only configuration_id and runtime.cli_version; copy the accepted single-case experiment changing only IDs/references/explicit declaration authority. Existing resolver supports these names. No module, generated counterpart, grader or backend change.","kind":"mechanical_transformation"}
completion_conditions:
  - 別IDの2構成がcodex-cli 0.164.0を宣言し、既存の単一レビュー課題と2反復をbalanced順の4セルへ通常resolveで固定する。既存model・reasoning・instruction・tool policy・環境を維持し、旧IDを新しい版へ付け替えない。
  - 旧定義、凍結履歴、課題、gold、runner・verifier・比較器を変更せず、追加入力と説明をRoot-onlyに保つ。新しい版の宣言や模擬実行を実providerの起動、追加課金なし、隔離権限やIssue15の元条件達成へ読み替えない。
  - 既存の評価consumer全試験を維持し、新しい版付き入力の正常なresolve/run/verify/compareを所有する模擬runtimeと実Bubblewrapで確認する。生イベント非解析、独立gold、元の比較結果と実provider未確認の区別を保持する。
completion_witness_map:
  - {"condition_sha256":"sha256:3233045f0e991ef359daee7ef6c91d89e5a885a65a50d1f897e0dd8d63bb00a2","witness":"python3 scripts/agent-eval.py resolve evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json"}
  - {"condition_sha256":"sha256:0ea5dfec52d3fed8c49f8a52bc89f3e1fab810af3f76bc8b350a055b945058c6","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:bbfbf2eff00e08885b9a5d540e42e73bf305060080965979e998109837f01dd9","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - evals/configurations/codex-cli-0-164-0.json
  - evals/configurations/codex-cli-0-164-0-replica.json
  - evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - references/orchestration.md
focused_validation:
  - python3 scripts/agent-eval.py resolve evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json
  - python3 scripts/check-copier-template.py
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - CLI0.164.0を宣言する別IDの2構成と既存レビュー課題のbalanced・2反復実験を追加し、通常resolverで4セルへ固定する。旧定義・履歴、既存model/reasoning/task/environmentと権限を保持し、Root-onlyの説明に実評価の未確認条件を残す。実providerやIssue完了を宣言しない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f60ed19e8231e10cfc9c78767d4153b41f09832b44b4b72085e1e35e7ee68f88","stage":"focused","witness":"python3 scripts/agent-eval.py resolve evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json"}
checked_summary_ja: 既存履歴を保持したCLI版付きレビュー評価入力を追加する

## Decisions

- Tier1/ClassB ordinary risk and ambiguity; one indivisible acceptance item and five exact Root-only paths. Data/guide/changelog only; no new test for copied values, no new policy/controller/backend or generated counterpart.
- Use the observed existing CLI0.164.0 metadata as a version declaration in separate IDs. Keep gpt-5.6-terra at medium, identical instructions/tool policy/environment, original source/gold, balanced ordering and two repetitions. Do not downgrade/install a CLI or repin codex-current or historical records.
- The owner instructed: そちらで進められる部分は進めて良い。完了したらこちらでするべき作業を詳細にわかりやすく説明せよ。 This grants the stated local development work, not unconfirmed effects. Complete through independent exact-target review, unchanged focused/mandatory validation, granular commits and managed local publication/retirement; no push.
- Plan564 remains accepted/checked and its original state, review/failure/candidate lineage and unknown observations remain retained. This is an independent necessary input implementation, not its successor or historical reset.
- A fresh real evaluation stays a separately gated unnumbered operation after publication. Establish exact runtime, subscription/no-extra-charge, payload and isolated-container/credential-copy conditions first. No manual login refresh, payment/account/endpoint change, image build/pull, privilege relaxation or refused-request retry follows from this plan.
- At wrap-up distinguish software input acceptance, fake-runtime proof, genuine same-cell provider evidence and empirical comparison. Update only whole proven Issue conditions and explain remaining owner-specific targets, actions and checks without exposing credentials/private settings.

## Tasks

- [ ] Read the original Issue15 same-cell condition, accepted Plan564, current policy and original runtime mismatch/prototype; freeze original input/fixture hashes and exact new scope without starting a model.
- [ ] Add only the separate version-qualified configuration pair and single-case experiment, preserving every non-identity setting and the old files/history. Use existing resolver/parser and no runtime/policy/template code changes.
- [ ] After actual new-input CLI smoke, update the existing guide and changelog with exact commands, immutable historical-input distinction and unresolved runtime/data/cost/isolation effects.
- [ ] Obtain independent clearing review of the exact five-path target and run every declared focused plus both original mandatory commands in this task own locked environment. Record any failure through existing diagnosis gates before repairs.
- [ ] Accept/commit only the exact reviewed/validated diff, complete/archive via existing commands, managed-publish to exact dev and retire the task checkout/branch. Prove the published selected resolver without model calls; no push.
- [ ] Keep original Issue15 real-review criteria unchecked unless separately authorized genuine same-cell evidence exists. Continue permitted read-only condition verification and give the owner exact remaining targets/actions/checks; do not ask for redundant general approval.

## Validation Notes
