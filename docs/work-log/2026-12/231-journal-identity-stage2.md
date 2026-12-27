# 実行状態の記録ファイルの同一性の設計し直し 段階2: 採用の指定

- Issue: [#231](https://github.com/rectaris/temp_project/issues/231)
- プルリクエスト: [#233](https://github.com/rectaris/temp_project/pull/233)
- 完了日: 2026-12-26
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- 採用する制御コードのコミットは、段階1のプルリクエスト #232（https://github.com/rectaris/temp_project/pull/232）のマージコミット `f72696cd0a48ee9314e32ef727050f665680bdb1` とする。
  理由は、段階1の完了記録（docs/work-log/2026-12/231-journal-identity-stage1.md）の残件で、段階2を「方針の採用先をこの段階の確定コミットへ進める」と定めていることと、前例（書き込みの受け皿の段階4、プルリクエスト #224）でも実装のプルリクエストのマージコミットを採用先に指定した形にそろえるためである。
  出典は、所有者の段階2開始の承認（2026-12-26）と、段階1の完了記録の残件の記述である。

## 変更の概要

- 方針ファイル（docs/agent/delegation-policy.json）の採用先（controller_adoption_commit）を、`f9521fcbd965cdd62e0c1d1ec6f9645f5a80af2b` から `f72696cd0a48ee9314e32ef727050f665680bdb1` へ進めた。
  これにより、実行管理の仕組みが採用済みとして読み込む制御コードが、段階1で入った新しい内容（管理記録の新設と同一性の3層化）になる。
- 方針の他の項目（方針の値、安全の条件、所有者の指示、出典、履歴の参照、書き込み委任の値）は変更していない。
- 生成元（template/docs/agent/delegation-policy.json.jinja）は変更していない。
  採用コミットは所有者に結び付く値であり、生成元では持たない形（null）が、そろい方の検査で求められているためである。

## 検証結果

- 行った検証（コマンド）:
  - `python3 scripts/check-copier-template.py`
  - 方針と採用に関わるテスト6件（tests.validation_tools.execution_state_core の NecessityExecutionTest から、採用コミットの前進だけを受け付ける確認、採用が保留の状態では実行を許可しない確認、別の方針では既定の方針の先頭を実行できない確認の3件と、DelegatedWriteTrialTest から、necessity-1 と necessity-2 の方針の読み取り、公開済み方針の確認の3件）
  - `python3 -m unittest tests.validation_tools.execution_state_core.DelegatedWriteTrialTest`
- 結果:
  - そろい方の検査は合格した。
  - 対象を絞ったテスト6件は合格した。
  - 試行のテスト一式（54件）は合格した。
- 確認した版: このプルリクエストの先頭コミット
- CI: （プルリクエストの CI リンクを記入する）
- 行っていない検証と、その理由:
  - 必須検証2件（scripts/lint-project-workflow.sh と tests/smoke.sh）の全体実行は、この VM では実行環境の事前確認が通らないため行っていない。全体の確認は CI で行う。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 実行管理の仕組みが採用済みとして読み込む制御コードの内容。
  段階3の正式な移行は、この採用が入った状態で行う。
- 戻す方法: このプルリクエストを revert する。採用先が前のコミットへ戻る。

## 残件

- 段階3: 正式な移行の操作で、凍結中の試行（Issue #225）を新しい管理方式へ登録する（Issue #231）。
- 段階4: 試行を親の独立レビューから再開し、検証、受け入れ、適用、コミットまで終える（Issue #231、試行側の完了は Issue #225 で扱う）。
