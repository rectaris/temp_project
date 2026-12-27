# 受け皿の軽い形への移行 段階2: 記録の同一性から物理的な番号の照合を外す

- Issue: [#244](https://github.com/rectaris/temp_project/issues/244)
- プルリクエスト: [#246](https://github.com/rectaris/temp_project/pull/246)
- 完了日: 2026-12-27
- 結果: 実装が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 進め方は、所有者の決定（2026-12-27、判断M は軽い形へ設計し直す、判断P は記録の同一性から物理的な番号の照合を外し、目的は管理記録の置き場所と記録が無い場合の扱いで保つ）に従う。
  この記録は、移行の設計（DELEGATED-WRITE-VESSEL-LIGHT-MIGRATION-DESIGN.md）の段階2の実施記録である。
- 外す対象は、試行（schema 9）に閉じた部分へ限った。
  計画側（schema 8）の記録の同一性と、レビューの修復の配置の確認は、今回の対象に含めない。
  計画側に同じ前提の置き違いが残ることは、既知の非対称として移行の設計に記録済みである。
- 管理記録の項目（physical、environment_history）は、形式の互換のために残す。
  physical は開始時に観測した値の記録としてだけ残し、拒否の条件には使わない。
  environment_history は今後追加しない（既存の記録はそのまま読める）。

## 変更の概要

- `scripts/execution-state-core.py` を変更した（生成元側の対応ファイル `template/.project-agent-workflow/scripts/execution-state-core.py` へも同じ変更を入れた）。
  - `control_confirm_trial_position` は、内容と確定位置の一致だけを見る形にした。
    物理的な同一性の確認の呼び出しと、そのための引数（journal_stat、confirm_environment）を外した。
    あわせて `trial_read_state` の confirm_environment 引数と、その呼び出し元の指定を外した。
  - `control_confirm_trial_physical` は、呼び出し元が無くなったため削除した。
  - `trial_append` の、物理的な番号による事前照合を外した。
    管理記録の physical と比べる照合（環境が変わった場合の拒否と、装置番号とファイル自体の番号の比較）と、管理記録を使わない場合に試行の状態自身の記録ファイルの番号と比べる照合の、両方である。
    同じ開いた状態での内容の照合（開始の記録の要約値、出来事の件数、末尾の要約値）は残した。
  - 中断した追記の確定の経路にある、物理的な同一性の確認の呼び出しを外した。
    確定の根拠は、出来事ごとの記録ファイルが保存された内容と一致すること（従来からある確認）に置く。
  - `control_confirm_trial_genesis` は変えていない。
    開始の記録の要約値と確定位置の固定は従来どおり行い、physical には観測値を記録するだけである。
- 仕様へ明記した。
  - `docs/agent/SPEC_EXECUTION_STATE.md` と `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md`: 記録の同一性の第2の層は内容と確定位置だけで判定し、physical は開始時の観測の記録としてだけ残ること、同じ内容への差し替えは（同じ環境でも、環境が変わった後でも）内容だけで受け付けることを書いた。
    第3の層は、開いた状態で記録された内容（開始の記録の要約値、出来事の件数、末尾の要約値）を確かめる形に直した。
    履歴へ閉じた実行の環境変更の重ね書きは、以前の形で確認された分の保存として残り、新しい環境確認は記録しないことを書いた。
- テストを直した。
  - `test_trial_journal_replacement_with_same_content_is_accepted`: 同じ内容の別ファイルへの差し替えが、内容と確定位置だけで受け付けられること（旧 `test_trial_journal_replacement_within_one_boot_is_refused`）。
  - `test_trial_new_environment_leaves_the_recorded_identity_untouched`: 環境が変わっても追記が進み、physical は開始時の観測のまま変わらず、environment_history は増えないこと（旧 `test_trial_new_environment_is_confirmed_after_boot_change`）。
  - `test_trial_pending_append_survives_boot_change`: 中断した追記と環境の変化が重なっても操作が完了し、physical と environment_history は変わらないこと（断言部分を直した）。
  - `test_closed_trial_reservation_recovery_ignores_boot_change`: 閉じた試行の予約の復旧が、環境の変化に影響されず、履歴の単位も本体の重ね書きも変わらないこと（旧 `test_closed_trial_environment_confirmation_survives_boot_change`）。
  - `test_trial_landed_recovery_adopts_same_content_journal`: 中断した追記の確定は、出来事ごとの記録ファイルの一致を根拠に進み、同じ内容の別ファイルへの差し替えでも確定位置が進むこと（旧 `test_trial_landed_recovery_refuses_swapped_journal`）。
  - テストの配分表（tests/validation-tools-assignment.json）の登録名を、新しいテスト名へ直した（区分と秒数は従来どおり）。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.validation_tools.execution_state_core.DelegatedWriteTrialTest`（クラス全体）
  - `python3 scripts/check-copier-template.py`
  - `python3 tests/validation-tools-shard.py --check-only`（shard-1、shard-3、shard-4）
- 結果:
  - 試行のクラス全体（54件）は合格した。
  - 書き直した5件と、追記まわりの関連3件（中断した追記の完了と再開、出来事ごとの記録ファイルの再開、確定位置の巻き戻しの拒否）は、最終形のコードで改めて実行し、合格した。
  - 仕様の別名の検査（SpecificationAliasTest）も合格した。
  - そろい方の検査と、配分表の照合（shard-1、shard-3、shard-4）は合格した。
  - クラス全体の合否は CI で確定する。
- 確認した版: このプルリクエストの先頭コミット
- 行っていない検証と、その理由:
  - 必須検証2件（scripts/lint-project-workflow.sh と tests/smoke.sh）の全体実行は、この VM では実行環境の事前確認が通らないため行っていない。全体の確認は CI で行う。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 試行（schema 9）の記録の読み取り、追記、中断した追記の確定、予約の復旧。
  計画側（schema 8）の記録の同一性は変えていない。
- 戻す方法: このプルリクエストを revert する。

## 残件

- 段階3（保護範囲の算出を外し、終結の区分を足す）、段階4（採用の指定）は、Issue #244 の段階として続く。
- 試行（Issue #225）の終結の実施は、段階4の後に行う。
