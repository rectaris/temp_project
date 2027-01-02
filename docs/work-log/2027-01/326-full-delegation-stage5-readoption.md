# 定義の組み替え 段階5: コントローラの再採用（controller_adoption_commit の前進）

- Issue: [#326](https://github.com/rectaris/temp_project/issues/326)
- PR: [#327](https://github.com/rectaris/temp_project/pull/327)
- 完了日: 2027-01-02
- 結果: 再採用の変更と確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の再開始に向けた再採用の記録）

## 決めたこと

- 再採用で名指すコミットは、この変更を作った時点の main の先頭 e7a1899de41486a5b0f354b3d793580e1483a36b（[PR #325](https://github.com/rectaris/temp_project/pull/325) のマージコミット）とした。
  - 開始の確認（necessity_verify_control）は、管理対象のファイルが採用コミットの内容と一致することを求める。
    e7a1899d は、[PR #323](https://github.com/rectaris/temp_project/pull/323) で変わった中心コードを含む、現在の main の先頭である。
- 世代（necessity-3）と許可範囲と safety と所有者の項目は変えない。
  - 仕様（docs/agent/SPEC_EXECUTION_STATE.md）の定めにより、同じ世代と同じ許可範囲のまま後のコントローラコミットを再採用することは、所有者が承認する変更として通常の PR の経路で行い、制度としての承認は引き継がれる。
  - この再採用は、ユーザーの決定（2027-01-02 19:57 JST）で承認済みの範囲である。
- 仕様の standing の節が名指す採用コミットも、方針ファイルと同じ値へそろえた。
  - 最初の採用が e44e8944 であったことは、経緯として残した。

## 経緯

- 段階4の採用（[PR #319](https://github.com/rectaris/temp_project/pull/319)、[Issue #317](https://github.com/rectaris/temp_project/issues/317)）で、controller_adoption_commit に e44e89440b3d0ce4a3812742c721f4fe2a52a7e0（[PR #316](https://github.com/rectaris/temp_project/pull/316) のマージコミット）を名指した。
- その後、[PR #323](https://github.com/rectaris/temp_project/pull/323) が実行管理の中心（scripts/execution-state-core.py）を変えた。
  管理対象のほかのファイルは、採用コミットから変わっていないことを実物で確かめた。
- 受け入れ記録の作り直し（[PR #325](https://github.com/rectaris/temp_project/pull/325)）のマージ後に再開始（standing-issue318-run2）を試みたところ、開始の確認が「prospective control dependency changed: scripts/execution-state-core.py」で拒否した。
  拒否は開始権の予約より前の段階で起き、予約も状態ファイルも作られず、消費されたものは無い。
- ユーザーが決定した（2027-01-02 19:57 JST）: 再採用と受け入れ記録の作り直しを進めて、再開始する。

## 変更の概要

- `docs/agent/delegation-policy.json` の controller_adoption_commit を、e44e89440b3d0ce4a3812742c721f4fe2a52a7e0 から e7a1899de41486a5b0f354b3d793580e1483a36b へ変えた。
  - schema_version、policy_version（necessity-3）、execution_mode、owner_instruction、owner_source、safety、write_delegation は変えていない。
- `docs/agent/SPEC_EXECUTION_STATE.md` の standing の節が名指す採用コミットを、同じ値へそろえた。
- CHANGELOG.md の未リリース節へ、この再採用の記録を足した。
- プログラムと、配布側の固定対象ファイル（[Issue #288](https://github.com/rectaris/temp_project/issues/288)）には触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 採用後の実物の読み取り確認を、この変更のコミット（d0359f7f）を対象に行った。
    - 方針は necessity-3 として採用読み取りができ、execution_mode は codex_coordinated、write_delegation の state は standing、controller_adoption_commit は e7a1899de41486a5b0f354b3d793580e1483a36b である。
    - 共通の判定は、parent_direct_start が false、trial_start が false、standing_start だけ true を返した。
    - 制御対象ファイルの照合（necessity_verify_control）が合格した。
      再開始を拒否した確認そのものが、新しい採用コミットでは通ることを確かめた。
  - 恒常の委任のテスト（StandingDelegatedWriteTest、20件）は合格した。
  - python3 scripts/check-copier-template.py と python3 scripts/check-root-agent-policy.py と git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  - 静的な検査の部分は合格した。
    あわせて --static-only を CI=1 で実行し、全件合格した（workflow package lint passed）。
  - test-agent-eval.py の時点でスクリプトが止まった。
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
    なお、lint の全体実行と並行して行った最初の実行は、Copier の一時複製での Git のラッパーの読み取り失敗で止まった。
    単独で実行し直して合格したため、並行実行時の実行環境だけの問題と判断した。
  - 全体実行は、parent authority の材料の時点で、配置の確認がこの環境のファイルシステム（overlay）と合わずに止まった（「relevant attachment is stacked or shadowed」）。
    段階2から段階5で記録した実行環境だけの問題と同じである。
- 確認した版は、先頭 d0359f7f である（この完了記録の追加より前の状態）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: このリポジトリの開発側の方針の採用コミットだけであり、プログラムの動きと許可範囲は変わらない。
  配布先（生成されたプロジェクト）への影響は無い。
- 戻す方法: この PR を取り消すと、採用コミットは e44e8944 へ戻り、再開始はできない状態へ戻る。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、方針の要約値が変わるため、[Issue #318](https://github.com/rectaris/temp_project/issues/318) の受け入れ記録を作り直す PR を作る。
- そのマージ後に、開始の直前の確認（管理記録に閉じていない実行が無いこと、対象の [Issue #318](https://github.com/rectaris/temp_project/issues/318) と開いている PR の変更先が重ならないこと）を行い、schema 10 の実行を再開始する。
  開始の時点と実行の結果は、作成元チャットへ報告する。
