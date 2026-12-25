# 実行状態の記録ファイルの同一性の設計し直し 段階1: 制御コードの変更

- Issue: #231（https://github.com/rectaris/temp_project/issues/231）
- プルリクエスト: #232（https://github.com/rectaris/temp_project/pull/232）
- 完了日: 2026-12-25
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- 管理記録の置き場所は、ホーム直下の専用フォルダ `/home/hatch/.project-agent-workflow-control/v1/` とする（所有者の判断C、2026-12-25）。
- リポジトリの識別子は、GitHub のホスト名とリポジトリの数値 ID の組から作る新しい識別子を、管理記録の選択と複製をまたぐ承認の消費に使う（所有者の判断D、2026-12-25）。
- 管理記録が無い場合は、通常の操作（新しい実行の開始、レビュー、出来事の記録、終了、公開）を止め、初回の登録は専用の手続きでのみ行う（所有者の判断E、2026-12-25）。
- 同一性の確認は、寿命の異なる3つの役割に分ける（所有者の判断A、2026-12-25。設計は Codex の Astra と相談して組み直した）。

## 変更の概要

- 実行管理コード（scripts/execution-state-core.py）に、リポジトリごとに1つの管理記録（実行制御レコード）を新設した。試行の予約、schema 9 の実行ごとの確定位置、正式な移行の記録をここへ集める。
- 記録ファイル（journal）の同一性の確認を3層に分けた。実行自身の履歴（開始の記録と出来事の連鎖）、管理記録との照合（同じブート世代では装置番号とファイル自体の番号の組も含む）、追記時の同一ハンドルでの確認と追記。
- 管理記録が無い場合の停止、専用の初回登録（execution-control-init）、正式な移行の操作（execution-control-migrate）を追加した。
- 公開側（scripts/manage-task-worktrees.py）の試行の判定と、レビュー準備（scripts/project_workflow/native_review_inputs.py）の読み取りを、管理記録へ追随させた。
- 仕様（docs/agent/SPEC_EXECUTION_STATE.md と生成元側の対応する仕様）へ、管理記録の置き場所、識別子、3層の確認、移行の操作、ホーム全体の復元では巻き戻りうるという限界を反映した。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.validation_tools.execution_state_core.DelegatedWriteTrialTest`（新規7件を含む）
  - `python3 -m unittest tests.validation_tools.execution_state_core.NecessityExecutionTest`（fixture へ登録手順を追加）
  - `python3 -m unittest tests.validation_tools.worktrees.TaskPublicationTest`
  - レビュー準備の試行テスト4件（tests.validation_tools.native_review_inputs）
  - `python3 scripts/check-copier-template.py`
- 結果:
  - DelegatedWriteTrialTest は、新規7件（登録が無い場合の停止、複製をまたぐ承認の消費、同じブート世代での記録ファイル差し替えの拒否、ブート変更後の環境の確定、巻き戻しの拒否、保留中の操作の完了と再開、移行による登録）を含めて合格。
  - TaskPublicationTest は合格（24件）。
  - check-copier-template.py は合格（root と生成元側のそろい方を含む）。
  - この VM の環境に起因する既存の失敗2件は、変更前の状態でも同じ形で失敗することを実物で確認した（pr_review_repair の Git 能力の確認、候補の作業場所の diff ドライバーのテスト）。今回の変更による失敗ではない。
- 確認した版: このプルリクエストの先頭コミット
- CI: （プルリクエストの CI リンクを記入する）
- 行っていない検証と、その理由:
  - 必須検証2件（scripts/lint-project-workflow.sh と tests/smoke.sh）の全体実行は、この VM では実行環境の事前確認が通らないため行っていない。CI で確認する。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 実行管理コード、公開側の判定、レビュー準備と、それぞれの生成元側の対応ファイル。仕様2件。検証ツールのテストと配分表。
- 戻す方法: このプルリクエストを revert する。管理記録はリポジトリの外（/home/hatch/.project-agent-workflow-control/）にあり、revert では消えない。不要になった場合は所有者の判断で別途削除する。

## 残件

- 段階2: 採用の指定（方針の採用先をこの段階の確定コミットへ進める）を別のプルリクエストで行う（Issue #231）。
- 段階3: 正式な移行の操作で、凍結中の試行（Issue #225）を新しい管理方式へ登録する（Issue #231）。
- 段階4: 試行を親の独立レビューから再開し、検証、受け入れ、適用、コミットまで終える（Issue #231、試行側の完了は Issue #225 で扱う）。
