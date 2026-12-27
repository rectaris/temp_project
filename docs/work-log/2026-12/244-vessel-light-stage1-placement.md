# 受け皿の軽い形への移行 段階1: レビューの証拠の宛先の確認を書き込み権限の水準へ下げる

- Issue: [#244](https://github.com/rectaris/temp_project/issues/244)
- プルリクエスト: [#245](https://github.com/rectaris/temp_project/pull/245)
- 完了日: 2026-12-27
- 結果: 実装と実機での確認が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 進め方は、所有者の決定（2026-12-27、判断M は軽い形へ設計し直す、判断N は配置の確認を水準3へ下げる）に従う。
  この記録は、移行の設計（DELEGATED-WRITE-VESSEL-LIGHT-MIGRATION-DESIGN.md）の段階1の実施記録である。
- 水準3へ下げる対象は、レビューの経路の証拠の宛先だけに限った。
  当初の設計では、宛先の確認（external_destination）そのものから物理的な分離の証明の呼び出しを外す想定だった。
  実施時に実物で確かめたところ、external_destination はレビューの証拠以外にも、親が保持する受け入れ済み入力の束（verify_bundle、materialize）、構成員の記録（member_snapshots.py）、レビューの修復（pr_review_repair.py）から呼ばれていた。
  束と構成員の記録の宛先は、仕様（docs/agent/SPEC_EXECUTION_STATE.md の「親が保持する受け入れ済み入力」の節）が物理的な配置を明示的に求めており、判断Nの対象には含まれない。
  レビューの修復は判断Jで「後に分ける」と決まっている対象である。
  そのため、external_destination は変えず、証拠の宛先専用の確認を新しく足して切り替える形にした。
  移行の設計文書の該当箇所は、この実物確認に合わせて直した。

## 変更の概要

- `scripts/project_workflow/parent_authority.py` を変更した。
  - `review_evidence_destination` を追加した。
    残す確認は、宛先が親の指定した絶対パスであること、親フォルダが所有の条件（owned_directory）を満たすこと、宛先とその祖先がリポジトリのどの作業場所とも同じ実体でないことである。
    マウント表は参照しない。
    分離は、委任先の書き込み範囲がこの宛先を含まないことに寄せ、親が委任の開始前に確かめる（移行の設計の確かめる事項1）。
  - 作業場所の一覧の取得と、作業場所の外であることの確認を、従来の確認と共用する形に切り出した（`_repository_worktrees`、`_require_outside_worktrees`）。
    external_destination の判定は変えていない。
- `scripts/project_workflow/native_review_execution.py` の呼び出し2か所（証拠フォルダの作成時と、収集時の確認）を、新しい確認へ切り替えた。
- 生成元側の対応ファイル（`template/.project-agent-workflow/scripts/parent_authority.py`、`template/.project-agent-workflow/scripts/native_review_execution.py`）へも同じ変更を入れた。
- 仕様へ明記した。
  - `docs/agent/SPEC_EXECUTION_STATE.md`: 試行の節に、レビューの経路の証拠フォルダの確認の水準と、束と構成員の記録の宛先は物理的な配置の証明を維持することを書いた。
  - `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md`: 試行の箇条書きに、同じ内容を書いた。
- テストを追加した。
  - `test_review_evidence_destination_uses_write_authority_level`: 作業場所の中の宛先の拒否、所有の条件を満たさない親フォルダの拒否、マウント表を読めない場合でも作業場所の外の宛先が通ること。
  - テストの配分表（tests/validation-tools-assignment.json）へ、追加した1件を登録した（shard-5、実測 0.803 秒）。

## 実機での確認

この VM の実際のマウント構成で、新しい確認を実行した。

- 試行の証拠の置き場所の親フォルダ（~/workspace/dev/work/orchestrator-trial/stage5-trial/、所有の条件を満たす）の下の、まだ存在しない宛先は、新しい確認を通った。
  この宛先は、/home/hatch の重なりを含む配置であり、物理的な分離の証明では試行が止まり続けた対象である。
- 作業場所の中の宛先は拒否された。
- 試行の状態と候補には触れていない。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.validation_tools.parent_authority`（クラス全体）
  - `python3 scripts/check-copier-template.py`
  - `python3 tests/validation-tools-shard.py --check-only shard-5`
  - 実機での確認（上記の節）
- 結果:
  - 追加したテストは合格した。
  - クラス全体（76件）で残る失敗は1件（test_capable_git_keeps_malformed_query_status）だけである。
    この VM の git（2.56.1）が返す終了コードの違い（128 と 129）による、変更前からある環境に起因する失敗で、変更を含まない複製でも同じ失敗になることを確かめた。
    配置の確認とは関係がない。
    クラス全体の合否は CI で確定する。
  - そろい方の検査と、配分表の照合は合格した。
- 確認した版: このプルリクエストの先頭コミット
- 行っていない検証と、その理由:
  - 必須検証2件（scripts/lint-project-workflow.sh と tests/smoke.sh）の全体実行は、この VM では実行環境の事前確認が通らないため行っていない。全体の確認は CI で行う。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: レビューの経路（計画と試行の両方）の証拠フォルダの作成と収集の宛先の確認。
  それ以外の宛先の確認は変えていない。
- 戻す方法: このプルリクエストを revert する。

## 残件

- 段階2（記録の同一性から物理的な番号の照合を外す）、段階3（保護範囲の算出を外し、終結の区分を足す）、段階4（採用の指定）は、Issue #244 の段階として続く。
- 試行（Issue #225）の終結の実施は、段階4の後に行う。
