# 定義の組み替え 段階5: 最初の恒常の委任実行（Issue #318）の受け入れ記録の作り直し（コントローラ再採用に伴う再発行）

- Issue: [#328](https://github.com/rectaris/temp_project/issues/328)
- PR: [#329](https://github.com/rectaris/temp_project/pull/329)
- 完了日: 2027-01-02
- 結果: 受け入れ記録の作り直しと確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の再開始に向けた受け入れ記録の再発行の記録）

## 決めたこと

- 作り直しの結び付け先は、再採用後の方針とした。
  - policy_identity.policy_digest は、再採用を含む main の先頭 10d50855f814272e9f304c6ea6070c1445653c2e の方針ファイルの要約値（sha256:e4424c281804cb0b8723898bdb4701d601791385a14a901892f47af2b55ac7fd）である。
  - source_head は、同じ 10d50855 とした（[PR #325](https://github.com/rectaris/temp_project/pull/325) が [PR #323](https://github.com/rectaris/temp_project/pull/323) のマージコミットを名指した形と同じ）。
- 仕様を新しい改訂として記録し直した。
  - task_revision_digest は、仕様の文字列の要約値（sha256:b573c57881dd1b266811e1d31600e48337acab1505e3c6fa1e01385c6ca722ef）である。
  - 開始の権利は、新しい改訂から導かれる standing-a5b2269a92b7ce381cdcd991d6fb173fd2a024c0624e78c05df2df8afe80d96d になる。
- 作業の内容そのもの（対象、書き込み範囲、受け入れ条件、必須検証、担当定義の要約値）は変えていない。

## 経緯

- 段階4の採用（[PR #319](https://github.com/rectaris/temp_project/pull/319)）の後、最初の開始（standing-issue318-run1）は、担当定義が名指すモデルが提供されていないことによる、書き込み担当の起動失敗で停止した。
- ユーザーの決定（2027-01-02 15:52 JST）により、担当定義のモデル変更と、開始済みの試行を閉じる扱いの追加を [PR #323](https://github.com/rectaris/temp_project/pull/323) で行い、マージされた。
  止まった実行は、追加した扱い（delegated_attempt_launch_failed の記録と、拒否の閉鎖）で閉じた。
- 受け入れ記録の作り直し（[PR #325](https://github.com/rectaris/temp_project/pull/325)、[Issue #324](https://github.com/rectaris/temp_project/issues/324)）のマージ後に再開始（standing-issue318-run2）を試みたところ、開始の確認（necessity_verify_control）が「prospective control dependency changed: scripts/execution-state-core.py」で拒否した。
  方針ファイルの controller_adoption_commit は採用時の e44e8944 のままであり、[PR #323](https://github.com/rectaris/temp_project/pull/323) が中心コードを変えたため、現在の main の中心コードは採用コミットの内容と一致しなかった。
  拒否は開始権の予約より前の段階で起き、予約も状態ファイルも作られず、消費されたものは無い。
- ユーザーが決定した（2027-01-02 19:57 JST）: 再採用と受け入れ記録の作り直しを進めて、再開始する。
- 再採用は [PR #327](https://github.com/rectaris/temp_project/pull/327)（[Issue #326](https://github.com/rectaris/temp_project/issues/326)）で行い、マージされた（マージコミット 10d50855、2027-01-02）。
  世代（necessity-3）と許可範囲は変えていない。
- 方針ファイルの要約値が変わったため、この作り直しが必要になった。

## 変更の概要

- `docs/agent/delegated-write-executions/318-changelog-stage2-stage3.json` を作り直した。
  - policy_identity.policy_digest を、再採用後の方針ファイルの要約値へ変えた。
  - source_head を 10d50855f814272e9f304c6ea6070c1445653c2e へ変えた。
  - specification へ、再採用に伴う作り直しであることと、run2 の開始が拒否された経緯を追記し、task_revision_digest を新しい仕様から導き直した。
  - decision_basis へ経緯を追記した。
- プログラムと、配布側の固定対象ファイル（[Issue #288](https://github.com/rectaris/temp_project/issues/288)）には触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 中心の validate_standing_acceptance で、作り直した記録の形の確認を行った（記録はそのまま返った）。
  - 記録の中の要約値を実物と照合した。
    - 方針ファイルの要約値は、git show 10d50855 の内容の要約値と一致した。
    - profile の設定ファイル（.codex/agents/fast_scoped_worker.toml）の要約値（sha256:079f78427f57a413a53071ab0e6f787b00812021e7760f9da2f7866c8f4cfbdb）が、記録の値と一致した。
    - task_revision_digest が、仕様の文字列の要約値と一致した。
    - source_head（10d50855）が現在の main の先頭であることを確かめた。
  - 恒常の委任のテスト（StandingDelegatedWriteTest、20件）は合格した。
  - python3 scripts/check-copier-template.py と python3 scripts/check-root-agent-policy.py と git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  - 静的な検査の部分は合格した（copier template static check、Ruff、tracked text hygiene、triage coverage、external-service policy、root agent policy、各 self-test）。
  - スクリプトは test-agent-eval.py の時点で止まった。
    255件中、不合格105件とエラー23件とスキップ2件であり、段階2から段階5の完了記録に残した件数と一致する。
    原因は bwrap が新しいルートへ proc をマウントできないことであり、この VM の実行環境だけの問題である。
  - 残りのテストファイルはファイルごとに実行した。
    - 合格: test-template-feedback.py（33件）、test-template-feedback-collection.py（35件）、test-development-direction.py（31件、スキップ1件）、test-release-weight.py（8件）、test-stale-record-retirement.py（59件）、test-template-feedback-pipeline.py（REQUIRE_COPIER=1、1件）。
    - test-text-hygiene.py は33件中1件が不合格、test-verify-copier-update.py は96件中1件が不合格だった。
      いずれも Git のラッパー（hatch-git）が一時リポジトリの設定を取り除く、実行環境だけの問題であり、従来と同じである。
  - 集約テスト（tests/test-validation-tools.py）の全体実行は、この VM では行っていない。
    全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- tests/smoke.sh を実行した。
  - --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - 全体実行は、parent authority の材料の時点で、配置の確認がこの環境のファイルシステム（overlay）と合わずに止まった（「relevant attachment is stacked or shadowed」）。
    段階2から段階5で記録した実行環境だけの問題と同じである。
- 確認した版は、先頭 4e730bfd である（この完了記録の追加より前の状態）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 開発側の受け入れ記録の作り直しだけであり、プログラムの動きは変わらない。
  配布先（生成されたプロジェクト）への影響は無い。
- 戻す方法: この PR を取り消すと、受け入れ記録は旧い改訂へ戻り、再開始はできない状態へ戻る。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、開始の直前の確認（管理記録に閉じていない実行が無いこと、対象の [Issue #318](https://github.com/rectaris/temp_project/issues/318) と開いている PR の変更先が重ならないこと）を行い、schema 10 の実行を再開始する。
  開始の時点と実行の結果は、作成元チャットへ報告する。
