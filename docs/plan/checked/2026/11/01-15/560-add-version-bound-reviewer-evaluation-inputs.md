# Add separate CLI-version-bound reviewer replication inputs without rewriting prior definitions or authorizing live effects

status: checked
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
checked_summary_ja: CLI0.164.0を宣言する別構成と4セル実験を追加し、旧定義と実評価の権限境界を維持した

## Decisions

- Tier1/ClassB ordinary risk and ambiguity; one indivisible acceptance item and five exact Root-only paths. Data/guide/changelog only; no new test for copied values, no new policy/controller/backend or generated counterpart.
- Use the observed existing CLI0.164.0 metadata as a version declaration in separate IDs. Keep gpt-5.6-terra at medium, identical instructions/tool policy/environment, original source/gold, balanced ordering and two repetitions. Do not downgrade/install a CLI or repin codex-current or historical records.
- The owner instructed: そちらで進められる部分は進めて良い。完了したらこちらでするべき作業を詳細にわかりやすく説明せよ。 This grants the stated local development work, not unconfirmed effects. Complete through independent exact-target review, unchanged focused/mandatory validation, granular commits and managed local publication/retirement; no push.
- Plan564 remains accepted/checked and its original state, review/failure/candidate lineage and unknown observations remain retained. This is an independent necessary input implementation, not its successor or historical reset.
- A fresh real evaluation stays a separately gated unnumbered operation after publication. Establish exact runtime, subscription/no-extra-charge, payload and isolated-container/credential-copy conditions first. No manual login refresh, payment/account/endpoint change, image build/pull, privilege relaxation or refused-request retry follows from this plan.
- At wrap-up distinguish software input acceptance, fake-runtime proof, genuine same-cell provider evidence and empirical comparison. Update only whole proven Issue conditions and explain remaining owner-specific targets, actions and checks without exposing credentials/private settings.

## Tasks

- [x] Read the original Issue15 same-cell condition, accepted Plan564, current policy and original runtime mismatch/prototype; freeze original input/fixture hashes and exact new scope without starting a model.
- [x] Add only the separate version-qualified configuration pair and single-case experiment, preserving every non-identity setting and the old files/history. Use existing resolver/parser and no runtime/policy/template code changes.
- [x] After actual new-input CLI smoke, update the existing guide and changelog with exact commands, immutable historical-input distinction and unresolved runtime/data/cost/isolation effects.
- [x] Obtain independent clearing review of the exact five-path target and run every declared focused plus both original mandatory commands in this task own locked environment. Record any failure through existing diagnosis gates before repairs.
- [x] Accept/commit only the exact reviewed/validated diff, complete/archive via existing commands, managed-publish to exact dev and retire the task checkout/branch. Prove the published selected resolver without model calls; no push.
- [x] Keep original Issue15 real-review criteria unchecked unless separately authorized genuine same-cell evidence exists. Continue permitted read-only condition verification and give the owner exact remaining targets/actions/checks; do not ask for redundant general approval.

## Validation Notes

- 製品 `ea7cb31a2178d8f57688914eaae20a49cc7199aa` を受入れた。最終targetは `sha256:a0c3a808fd379f103eedbd5a8d5499259a7b520d9f79ca4f7b5cd479aded548a`、genesisは `sha256:20d40f9b4e91f9557d0a8c949c7c24e30b878e6612c376827df4afbf2bf55f0f`。親の受入れeventは `sha256:8e43106c44c4ad9254fd834fdf51ce838bfd989a502fb9575f896df9c685776d`。
- 実際の追加3入力を所有fixtureへ渡し、実CLIのresolve／run／verify／通常compare／選択compareを模擬Codex0.164.0と実Bubblewrapで通した。順序はbaseline1、replica1、replica2、baseline2で、全4セルの受入れとtrace観測、元の集計との一致、fixture入力のbytes不変を確認した。実providerの評価ではない。
- 元のfocused3コマンドはすべてexit0。通常resolverは4セルへ固定し、Copier整合検査は成功、評価consumerの全171件は成功した。既存3定義の実装前SHAを保ち、IDとCLI版以外の構成値、課題、順序、budgetと判定条件を維持した。新しい恒久テストは追加していない。
- 新しい独立native routeは継承turn0と実plan読取り1回を観測した。正式製品レビュー1回は、全required specsと5path全差分を直接読んだ別sessionで `REVIEW-VERDICT: none`。親が実コマンド、原本、receiptと対象を照合し、既存canonical reviewer registry経由で受領した。named profileの実行、provider解決後のmodelと請求額は未観測のまま。
- このtask自身のlocked環境で元の `scripts/lint-project-workflow.sh` と `tests/smoke.sh` が両方exit0で自然終了した。元の数値終了値、出力digestと開始／終了の原本を親の外部executionへ保存し、同じgenesis／targetに結び付けた。clockのfloat秒を整数へ変換したenvelopeは、nanosecond精度の実測を意味しない。
- 既存資格情報の差替えを検知した場合は、当該runを記録後に例外を伝播して後続セルを止める既存実装と、上記171件内の合成回帰を確認した。実資格情報のcopy／refreshが元loginへ影響しないことや、全影響の検知を証明したものではない。再認証、新しい実験ID、別account／modelへの変更は自動で行わない。
- 元accountの返却model一覧とquota情報は親の私有証拠に保持した。実サービス評価、将来の費用、自動購入、新containerの認証・権限へ読み替えない。保護を維持して資格情報を渡さない既存container probeはnamespace作成を拒否し、その呼出し以外の原因・安全性は断定していない。
- 実4セルは未着手。残る差分は、自動購入設定、信頼できる許可済み実行環境と資格情報利用の影響、固定合成課題の実送信／実行への適用。Podmanや新しいmicroVMを前提にせず、既存環境を確認する。元のIssue15のチェックと他の未達条件、Plan564の受入れと全履歴を保持する。
- このC2は管理公開を成立させるための暫定完了記録。上記の公開・退役・反映後resolverと所有者向け報告の成否は、このcommitに結び付く親の管理publication receipt、実CLI原本と最終報告を正本とする。これらが揃う前に作業全体の成功を報告しない。コードpushは行わない。
