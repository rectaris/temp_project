# 実測値の回収: rollout の turn_context からモデルと思考レベルを観測する

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#195](https://github.com/rectaris/temp_project/pull/195)
- 完了日: 2026-12-19
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- 段階1・2で見えた測定の設計の問題3点のうち、問題1（モデルと思考レベルの実測値が全66回で観測できなかった）の回収の本実装を行う。
  問題2（guarantees の引用行）の採点の決め方は、この変更には含めない。
  出典: ユーザーの承認（2026-12-19 13:46、推奨どおり進める）と、本実装から始める選択（2026-12-19 19:39）。
- 回収した値の意味は「CLI が解決した設定」とする。
  提供元が実際に使った値であるかは、利用者側の記録だけでは確定できないため、そのように書かない。
  出典: 整理文書 DESIGN-ISSUES.md と小さい確認の記録 DESIGN-FIXES.md（いずれも作業フォルダ）。

## 変更の概要

- `scripts/project_workflow/worker_backends.py`（生成側の `template/.project-agent-workflow/scripts/worker_backends.py` も同じ変更）:
  Codex の起動引数から `--ephemeral` を外した。
  セッションの rollout が stage した CODEX_HOME に書かれるようになり、scratch は従来どおり teardown で消える。
- `scripts/project_workflow/agent_eval_execution.py`:
  scratch が消される前に rollout を回収する `harvest_rollout_settings` を追加した。
  リンクをたどらず、上限（64ファイル、合計32MiB）の中で `sessions/` 配下の `rollout-*.jsonl` を読み、`turn_context` の `model` と `effort` を取り出す。
  全ての turn_context が同じ組でなければ未観測に落とし、turn_context の形が変わった場合（payload が object でない、値が文字列でない）も未観測に落とす。
  値は event の値と同じ報告のふるい（redactor と credential の形）を通す。
  rollout 自体は保持しない。
  telemetry は、rollout の値を `codex rollout turn_context (CLI-resolved settings)` という出所つきで `observed_model` と `observed_reasoning_settings` に記録する。
  event に model が載る CLI への備えとして、従来の event からの観測は fallback として残した。
- `scripts/project_workflow/agent_eval_verification.py`:
  検証側で `observed_reasoning_settings` を「実行側は決して観測しない」項目から外し、rollout 由来の観測値の形（status、supported、effort、出所）を検証するようにした。
  `observed_model` の出所として rollout を追加で認める。
  観測記録（observation）の `observed_reasoning_settings` は、telemetry の観測値をそのまま引き継ぐ。
- `tests/test-agent-eval.py`:
  fake Codex に rollout を書く振る舞いを追加し、回帰テストを足した。
  rollout からモデルと思考レベルが記録されること、起動引数に `--ephemeral` が無いこと、rollout の組が競合した場合と turn_context の形が変わった場合に未観測へ落ちること、検証後の観測記録へ引き継がれること、回収処理そのものの単体テスト（リンクをたどらないことを含む）。

## 検証結果

- 行った検証（コマンド）:
  - `git diff --check` と、変更した5ファイルの `python3 -m py_compile`。
  - `python3 scripts/check-copier-template.py`（root と生成側のそろい方を含む）。
    最初の実行では、新しい複製の作業ファイルのモードが記録と違う（`.githooks/pre-commit` が 770）ために止まったが、記録どおり 755 へ戻すと合格した。
    内容の変更ではない。
  - 回収処理の単体テスト（RolloutHarvestTest、4件）。
  - bwrap を使わない形での実物確認:
    この VM の Codex CLI 0.179.0 を、stage した CODEX_HOME と変更後の起動引数の形（`--ephemeral` なし）で短く実行し、実装した回収処理が `model = gpt-6.2-sol`、`effort = low`（指定した設定と一致）を回収できることを確認した。
  - 対象テスト（RunTelemetryTest の新3件と VerifyAcceptanceTest の新1件）は、この VM では bwrap が使えない環境シグネチャ（bubblewrap-unusable）のため実行できず、CI に委ねた。
- 結果:
  - 静的チェック、Copier 整合チェック、単体テスト4件、bwrap を使わない実物確認は合格。
  - 対象テストのローカル実行は環境シグネチャで停止したため、合否は CI の結果で確認する。
- レビュー指摘への対応:
  Codex レビューから3件の指摘を受け、いずれも正しいと判断してコミット 48437718 で直した。
  - 回収の走査が途中の要素のリンクをたどる問題: 検証済みディスクリプタから相対に開く形（各要素に O_DIRECTORY | O_NOFOLLOW）へ書き直した。
  - 発見の段階で上限が効いていない問題: ファイル数の上限に達した時点で走査を止め、要素の総数（4096）と深さ（8）にも上限を置いた。
  - 壊れた JSON 行を読み飛ばす問題: 1行でも壊れていれば回収全体を未観測に落とすようにした。
  対応後、単体テストは6件合格し、bwrap を使わない実物確認でも回収できることを再確認した。
  再レビューでは、さらに2件の指摘を受けた。
  turn_context に effort の項目自体が無い場合を記録された null と読んでしまう問題と、深く入れ子になった JSON で RecursionError が回収から漏れる問題である。
  いずれも正しいと判断し、コミット 82ca7035 で直した（項目が無い場合は形の変化として回収全体を未観測に落とす。RecursionError も壊れた記録として同じ扱いにする。単体テストは8件合格）。
- 確認した版: プルリクエスト #195 の最初のコミット 6d446c67 から先頭 1244d9bf までの内容（検証はコミット前の同じ内容で実施した）。
  レビュー指摘への対応（48437718）では、単体テストと実物確認をやり直した。
- 行っていない検証と、その理由:
  - bwrap と組み合わせた実際の評価実行での回収確認は、この VM では bwrap の事前確認が通らないため行っていない。
    段階3の準備（VPS）で行う。
  - リポジトリ全体のテスト一式は、PR 前検証の手順どおり CI に委ねた（ローカルでは対象範囲だけを確認する決まりのため）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 評価実行の観測（telemetry と観測記録）だけ。
  課題、採点の条件、比べ方は変えていない。
  過去の実行記録（段階1・2）も書き換えていない。
  段階1・2の比較で付いた model_identity_not_confirmed と reasoning_settings_not_confirmed は、過去分についてはそのまま残る（rollout が無いため復元できない）。
- 戻す方法: このプルリクエストを revert する。

## 追記（PRコメントゲートからの転送への対応）

- 転送された3件（シンボリックリンク P1、探索上限 P2、壊れた記録 P2）は、いずれも 48437718 で対応済みで、スレッドは解決済みだった。
  実物で再確認したところ、探索上限については上限を効かせる回帰テストが無かったため、ファイル数・総エントリ数・深さの3件を追加した。
  RolloutHarvestTest は11件すべて合格した。

## 残件

- bwrap と組み合わせた回収の確認は、段階3の準備（VPS）で行う。
- 問題2（guarantees の引用行）は、物差しの変更として別の判断に分かれたままである。
- 段階3以降の測定は、引き続き [#183](https://github.com/rectaris/temp_project/issues/183) で扱う。
