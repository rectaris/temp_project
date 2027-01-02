# 定義の組み替え 段階5: 最初の恒常の委任実行の受け入れ記録

- Issue: [#320](https://github.com/rectaris/temp_project/issues/320)
- PR: [#321](https://github.com/rectaris/temp_project/pull/321)
- 完了日: 2027-01-02
- 結果: 受け入れ記録を追加し、確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の準備の記録）

## 決めたこと

- 最初の恒常の委任の実行の対象は、段階5の準備（FULL-DELEGATION-STAGE5-FIRST-RUN-PREP.md）で選んだ [Issue #318](https://github.com/rectaris/temp_project/issues/318) とした。
  - CHANGELOG.md の未リリース節へ、定義の組み替えの段階2の変更（[PR #308](https://github.com/rectaris/temp_project/pull/308)、[PR #310](https://github.com/rectaris/temp_project/pull/310)、[PR #312](https://github.com/rectaris/temp_project/pull/312)、[PR #314](https://github.com/rectaris/temp_project/pull/314)）と段階3の変更（[PR #316](https://github.com/rectaris/temp_project/pull/316)）の記録を足す作業である。
  - 書き込み範囲の CHANGELOG.md は、検証の権威の固定分類（規則 mandatory-validation-fixed-scope-v1）に当たらないことを、中心の判定で確認済みである。
- 受け入れ記録の内容は、準備で中心の形の確認（validate_standing_acceptance）を通した案のとおりとした。
  - 段階4と段階5を圧縮するユーザーの決定（2027-01-02）により、段階5の開始の確認は済んだものとして扱う。
- 実行の開始は、この PR のマージ後に、開始の直前の確認を行ってから行う。
  - 開始の土台は、受け入れ記録が main へ入った後の main の先頭に固定する。
  - 記録の中の source_head（e44e89440b3d0ce4a3812742c721f4fe2a52a7e0）は、その先頭の祖先であることを開始の時点で確かめる。

## 変更の概要

- `docs/agent/delegated-write-executions/318-changelog-stage2-stage3.json` を追加した。
  - 書き込み範囲は CHANGELOG.md だけ。Tier 1、risk は low、ambiguity は low、capability は bounded_implementation、profile は fast_scoped_worker。
  - 方針の同一性は、採用済みの necessity-3 の方針ファイル（[PR #319](https://github.com/rectaris/temp_project/pull/319) で採用、要約値 sha256:79ebea9e955e1fee3937c9df4515edb9ab4b04811802f212077383d38df2c145）と一致する。
  - 必須検証は tests/smoke.sh と scripts/lint-project-workflow.sh の2件で、検証の経路はテスト実行用ホストへの受け渡し（vps_handoff）だけである。
  - 所有者に残された判断は含まない（owner_decisions は空）。
- プログラムと、配布側の固定対象ファイルには触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 中心の validate_standing_acceptance で、追加した記録の形の確認を行った（記録はそのまま返った）。
  - 記録の中の要約値を実物と照合した。
    - 方針ファイルの要約値と、profile の設定ファイル（.codex/agents/fast_scoped_worker.toml）の要約値と、specification の文字列の要約値（中心の digest 関数）が、記録の値と一致した。
    - source_head（e44e8944）が現在の main の先頭（510c8568、[PR #319](https://github.com/rectaris/temp_project/pull/319) のマージコミット）の祖先であることを確かめた。
  - python3 scripts/check-copier-template.py と git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  - 静的な検査の部分は合格した。受け入れ記録のファイルの末尾の改行の不足を lint が指摘したため、改行を足してから実行し直した。
  - test-agent-eval.py より前のテストファイルは合格した。
  - test-agent-eval.py は255件中、不合格105件とエラー23件とスキップ2件だった。
    原因は bwrap が新しいルートへ proc をマウントできないことであり、段階2から段階4で記録した、この VM の実行環境だけの問題と同じである（件数も一致する）。
  - 残りのテストファイルはファイルごとに実行した。
    - 合格: test-template-feedback.py（33件）、test-template-feedback-collection.py（35件）、test-development-direction.py（31件、スキップ1件）、test-release-weight.py（8件）、test-stale-record-retirement.py（59件）、test-template-feedback-pipeline.py（1件、REQUIRE_COPIER=1）。
    - test-text-hygiene.py は33件中1件が不合格、test-verify-copier-update.py は96件中1件が不合格だった。
    いずれも Git のラッパー（hatch-git）が一時リポジトリの設定を取り除く、実行環境だけの問題であり、従来と同じである。
  - 集約テスト（tests/test-validation-tools.py）の全体実行は、この VM では行っていない。
    全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- tests/smoke.sh を実行した。
  - --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - 全体実行は、parent authority の材料の時点で、配置の確認がこの環境のファイルシステム（overlay）と合わずに止まった（「relevant attachment is stacked or shadowed」）。
    段階2から段階4で記録した実行環境だけの問題と同じである。
- 確認した版は、先頭 48ce026a である（この記録の追加より前の状態）。
- PR の CI は、先頭 48ce026a で全件完了し、不合格は無かった（合格6件、スキップ7件）。
  CI の実行: https://github.com/rectaris/temp_project/actions/runs/53256162584

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 開発側の受け入れ記録の追加だけであり、プログラムの動きは変わらない。
  配布先（生成されたプロジェクト）への影響は無い。
- 戻す方法: この PR を取り消すと、受け入れ記録が無くなり、実行は開始できない状態へ戻る。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、開始の直前の確認（管理記録に閉じていない実行が無いこと、対象の Issue #318 と開いている PR の変更先が重ならないこと）を行い、schema 10 の最初の実行を開始する。
