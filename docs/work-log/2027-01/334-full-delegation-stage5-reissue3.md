# 定義の組み替え 段階5: 最初の恒常の委任実行（Issue #318）の受け入れ記録の作り直し（振り分け受け付け実装後の再採用に伴う再発行）

- Issue: [#334](https://github.com/rectaris/temp_project/issues/334)
- PR: [#335](https://github.com/rectaris/temp_project/pull/335)
- 完了日: 2027-01-03
- 結果: 受け入れ記録の作り直しと確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の再開始に向けた受け入れ記録の再発行の記録）

## 決めたこと

- 作り直しの結び付け先は、再採用後の方針とした。
  - policy_identity.policy_digest は、再採用を含む main の先頭 e1cd8cfbd2fa2688ec8bac2bc1d4e220b3df1d56 の方針ファイルの要約値（sha256:05187a497ace046f4fb587bbd5f720bd8ec77a0c6c1b7c3fe40e2a3d583fdcd5）である。
  - source_head は、同じ e1cd8cfb とした（[PR #329](https://github.com/rectaris/temp_project/pull/329) が [PR #327](https://github.com/rectaris/temp_project/pull/327) のマージコミットを名指した形と同じ）。
- 仕様を新しい改訂として記録し直した。
  - task_revision_digest は、仕様の文字列の要約値（sha256:fbbb5068a0920bb8dfb77e0e4713c77fe518b15925ec25a550015c51127ee071）である。
  - 開始の権利は、新しい改訂から導かれる standing-02dd2122315b57329596c08e5cb1990a52055b7d9f523611465482d151b7396c になる。
- 作業の内容そのもの（対象、書き込み範囲、受け入れ条件、必須検証、担当定義の要約値）は変えていない。

## 経緯

- 再開始（standing-issue318-run3）は、候補の作成と受け取りまで進んだが、独立レビューの振り分けの経路（scripts/project_workflow/native_review_execution.py）が恒常（schema 10）を明示的に拒否したため、親の独立レビューの段階で停止した。
  変更の適用、必須検証、コミット、push、PR は行われていない。
- ユーザーが決定した（2027-01-02 21:59 JST）: 振り分けの受け付けを実装し、実行 run3 は閉じて開始し直す。
- 振り分けの受け付けは [PR #331](https://github.com/rectaris/temp_project/pull/331)（[Issue #330](https://github.com/rectaris/temp_project/issues/330)）で実装し、マージされた（マージコミット e1f514df、2027-01-02）。
- native_review_execution.py は採用コミットへ結び付く native の依存の1つであるため、コントローラの再採用を [PR #333](https://github.com/rectaris/temp_project/pull/333)（[Issue #332](https://github.com/rectaris/temp_project/issues/332)）で行い、マージされた（マージコミット e1cd8cfb、2027-01-02）。
  世代（necessity-3）と許可範囲は変えていない。
- 方針ファイルの要約値が変わったため、この作り直しが必要になった。

## 変更の概要

- `docs/agent/delegated-write-executions/318-changelog-stage2-stage3.json` を作り直した。
  - policy_identity.policy_digest を、再採用後の方針ファイルの要約値へ変えた。
  - source_head を e1cd8cfbd2fa2688ec8bac2bc1d4e220b3df1d56 へ変えた。
  - specification へ、振り分けの受け付けの実装と再採用に伴う作り直しであることと、run3 が候補の受け取りまで進んで独立レビューの振り分けの拒否で止まった経緯を追記し、task_revision_digest を新しい仕様から導き直した。
  - decision_basis へ経緯を追記した。
- プログラムと、配布側の固定対象ファイル（[Issue #288](https://github.com/rectaris/temp_project/issues/288)）には触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 中心の validate_standing_acceptance で、作り直した記録の形の確認を行った（記録はそのまま返った）。
  - 記録の中の要約値を実物と照合した。
    - 方針ファイルの要約値は、git show e1cd8cfb の内容の要約値と一致した。
    - profile の設定ファイル（.codex/agents/fast_scoped_worker.toml）の要約値（sha256:079f78427f57a413a53071ab0e6f787b00812021e7760f9da2f7866c8f4cfbdb）が、記録の値と一致した。
    - task_revision_digest が、仕様の文字列の要約値と一致した。
    - source_head（e1cd8cfb）が現在の main の先頭であることを確かめた。
  - 恒常の委任のテスト（StandingDelegatedWriteTest、20件）は合格した。
  - python3 scripts/check-copier-template.py と python3 scripts/check-root-agent-policy.py と git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  - 静的な検査の部分は合格した（copier template static check、Ruff、tracked text hygiene、triage coverage、external-service policy、root agent policy、各 self-test）。
  - スクリプトは test-agent-eval.py の時点で止まった。
    255件中、不合格105件とエラー23件とスキップ2件であり、段階2から段階5の完了記録に残した件数と一致する。
    原因は bwrap が新しいルートへ proc をマウントできないことであり、この VM の実行環境だけの問題である。
  - 残りのテストファイルはファイルごとに実行した。
    - 合格: test-template-feedback.py（33件）、test-template-feedback-collection.py（35件）、test-development-direction.py（31件、スキップ1件）、test-release-weight.py（8件）、test-stale-record-retirement.py（59件）、test-template-feedback-pipeline.py（1件。TMPDIR をホーム側へ向け直した実行であり、/tmp のままでは一時複製の書き込みで容量不足になった）。
    - test-text-hygiene.py は33件中1件が不合格、test-verify-copier-update.py は96件中1件が不合格だった。
      いずれも Git のラッパー（hatch-git）が一時リポジトリの設定を取り除く、実行環境だけの問題であり、従来と同じである。
  - 集約テスト（tests/test-validation-tools.py）の全体実行は、この VM では行っていない。
    全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- tests/smoke.sh を実行した。
  - --harness-profile-preservation（REQUIRE_COPIER=1、TMPDIR はホーム側）は合格した。
  - 全体実行は、parent authority の材料の時点で「descriptor mount and snapshot identity differ」で止まった。
    段階2から段階5で記録した実行環境だけの問題と同じである。
- 確認した版は、先頭 c6e22edc である（この完了記録の追加より前の状態）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 開発側の受け入れ記録の作り直しだけであり、プログラムの動きは変わらない。
  配布先（生成されたプロジェクト）への影響は無い。
- 戻す方法: この PR を取り消すと、受け入れ記録は旧い改訂へ戻り、再開始はできない状態へ戻る。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、実行 standing-issue318-run3 を delegated_attempt_closed（outcome rejected）で閉じ、開始の直前の確認を行い、新しい実行で [Issue #318](https://github.com/rectaris/temp_project/issues/318) を開始し直して最後まで進める。
  開始の時点と実行の結果は、作成元チャットへ報告する。
