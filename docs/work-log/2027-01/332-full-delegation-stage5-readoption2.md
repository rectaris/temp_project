# 定義の組み替え 段階5: コントローラの再採用（controller_adoption_commit の前進、2回目）

- Issue: [#332](https://github.com/rectaris/temp_project/issues/332)
- PR: [#333](https://github.com/rectaris/temp_project/pull/333)
- 完了日: 2027-01-02
- 結果: 再採用の変更と確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の開始し直しに向けた再採用の記録）

## 決めたこと

- 再採用で名指すコミットは、この変更を作った時点の main の先頭 e1f514df669ae0197d255c5235db86bd9a0e483c（[PR #331](https://github.com/rectaris/temp_project/pull/331) のマージコミット）とした。
  - 開始の確認（necessity_verify_control）は、管理対象のファイルが採用コミットの内容と一致することを求める。
    e1f514df は、[PR #331](https://github.com/rectaris/temp_project/pull/331) で変わった native の依存（scripts/project_workflow/native_review_execution.py）を含む、現在の main の先頭である。
- 世代（necessity-3）と許可範囲と safety と所有者の項目は変えない。
  - 仕様（docs/agent/SPEC_EXECUTION_STATE.md）の定めにより、同じ世代と同じ許可範囲のまま後のコントローラコミットを再採用することは、所有者が承認する変更として通常の PR の経路で行い、制度としての承認は引き継がれる。
  - この再採用は、ユーザーの決定（2027-01-02 21:59 JST、振り分けの受け付けの実装と開始し直し）で承認済みの範囲である。
- 仕様の standing の節が名指す採用コミットも、方針ファイルと同じ値へそろえた。
  - 最初の採用が e44e8944 で、前回の再採用が e7a1899d（[Issue #326](https://github.com/rectaris/temp_project/issues/326)）であったことは、経緯として残した。

## 経緯

- 前回の再採用（[PR #327](https://github.com/rectaris/temp_project/pull/327)、[Issue #326](https://github.com/rectaris/temp_project/issues/326)）で、controller_adoption_commit を e7a1899de41486a5b0f354b3d793580e1483a36b へ進めた。
- その後、受け入れ記録の作り直し（[PR #329](https://github.com/rectaris/temp_project/pull/329)）がマージされ、最初の恒常の委任実行を再開始した（standing-issue318-run3）。
  候補の作成と受け取りまで進んだが、独立レビューの振り分けの経路（scripts/project_workflow/native_review_execution.py）が恒常（schema 10）を明示的に拒否したため、親の独立レビューの段階で停止した。
- ユーザーが決定した（2027-01-02 21:59 JST）: 振り分けの受け付けを実装し、実行 run3 は閉じて開始し直す。
- [PR #331](https://github.com/rectaris/temp_project/pull/331)（[Issue #330](https://github.com/rectaris/temp_project/issues/330)）で振り分けの受け付けを実装し、マージされた（マージコミット e1f514df、2027-01-02 23:18 JST）。
  native_review_execution.py は採用コミットへ結び付く native の依存の1つであるため、開始し直しの前に再採用が要る。

## 変更の概要

- `docs/agent/delegation-policy.json` の controller_adoption_commit を、e7a1899de41486a5b0f354b3d793580e1483a36b から e1f514df669ae0197d255c5235db86bd9a0e483c へ変えた。
  - schema_version、policy_version（necessity-3）、execution_mode、owner_instruction、owner_source、safety、write_delegation は変えていない。
- `docs/agent/SPEC_EXECUTION_STATE.md` の standing の節が名指す採用コミットを、同じ値へそろえた。
- CHANGELOG.md の未リリース節へ、この再採用の記録を足した。
- プログラムと、配布側の固定対象ファイル（[Issue #288](https://github.com/rectaris/temp_project/issues/288)）には触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 採用後の実物の読み取り確認を、この変更のコミット（7c24b577）を対象に行った。
    - 方針は necessity-3 として採用読み取りができ、controller_adoption_commit は e1f514df669ae0197d255c5235db86bd9a0e483c である。
    - 共通の判定は、parent_direct_start が false、trial_start が false、standing_start だけ true を返した。
    - 制御対象ファイルの照合（necessity_verify_control）が合格した。
      開始し直しを拒否する確認そのものが、新しい採用コミットでは通ることを確かめた。
  - 恒常の委任のテスト（StandingDelegatedWriteTest、20件）は合格した。
  - python3 scripts/check-copier-template.py と python3 scripts/check-root-agent-policy.py と git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）の --static-only を CI=1 で実行し、全件合格した（workflow package lint passed）。
  - 全体実行は、従来の完了記録と同じく test-agent-eval.py の実行環境だけの問題（bwrap が新しいルートへ proc をマウントできないこと）で止まることが分かっているため、この変更では静的な検査の全体合格と対象を絞った確認で確かめた。
    集約テストの全体実行は、この VM では行っていない（ユーザーの決定、2027-01-02）。
    全体の確認は、この PR の CI に任せる。
- tests/smoke.sh を実行した。
  - --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
    なお、この VM の /tmp は 512MB の tmpfs であり、最初の実行は Copier の一時複製の容量不足で止まった。
    TMPDIR をホーム側のファイルシステムへ向けて実行し直し、合格した。
  - 全体実行は、parent authority の材料の時点で「descriptor mount and snapshot identity differ」で止まった。
    段階2から段階5で記録した、配置とマウントに関する実行環境だけの問題と同じ種類である。
- 確認した版は、先頭 7c24b577 である（この完了記録の追加より前の状態）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: このリポジトリの開発側の方針の採用コミットだけであり、プログラムの動きと許可範囲は変わらない。
  配布先（生成されたプロジェクト）への影響は無い。
- 戻す方法: この PR を取り消すと、採用コミットは e7a1899d へ戻り、開始し直しはできない状態へ戻る。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、方針の要約値が変わるため、[Issue #318](https://github.com/rectaris/temp_project/issues/318) の受け入れ記録を作り直す PR を作る。
- そのマージ後に、実行 standing-issue318-run3 を delegated_attempt_closed（outcome rejected）で閉じ、開始の直前の確認を行い、新しい実行で [Issue #318](https://github.com/rectaris/temp_project/issues/318) を開始し直して最後まで進める。
  開始の時点と実行の結果は、作成元チャットへ報告する。
