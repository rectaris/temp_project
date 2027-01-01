# 定義の組み替え 段階1 PR-2: schema 10（恒常の委任）の記録の形の追加

- Issue: [#297](https://github.com/rectaris/temp_project/issues/297)
- 完了日: 2027-01-01
- 記録の種別: 通常

## 決めたこと

この作業で確定した点は、実施の状態ファイル（FULL-DELEGATION-IMPLEMENTATION-STATE.md）の「PR-2 で確定する点」に記録した。
要点は次のとおりである。

- 独立レビューの担い手は、取りまとめ役（親）である。
候補を作った実装担当は、自分の候補の差分の確認と独立レビューを兼ねない。
schema 9 の `parent_review` と同じ形である。
- 「番号つき計画の経路を新しい開始の入口として閉じる」のは段階4で行う。
この変更では schema 8・9 の新しい開始自体は止めない。
この変更で行うのは、schema 10 の開始が番号つき計画の経路を通らないこと（依頼元は Issue）と、採用済みの necessity-3 方針でのみ開始可能なことである。
- 開始の権利の予約は、管理記録（制御レコード）の `reservations` に、開始の権利の識別子をキーとして置く。
開始の権利の識別子は、作業の識別（`task_id`）と内容の改訂を表す値（`task_revision_digest`）から決まる固定の値である。
予約の記録の形は試行と同じ `{run_id, state_path, genesis_digest, closed}` とし、実行の記録は `schema_version` 10 と `start_right_id` を持つ（試行の `approval_id` に当たる）。
開始の権利は一度だけ使え、別の実行や別の複製で復活しない。
同時に開いている委任の実行は、試行と恒常を通して1つだけである（試行の開始の確認と同じ予約を見ることで、両方向に効く）。
- 受け入れ記録の置き場所は `docs/agent/delegated-write-executions/<Issue番号>-<slug>.json` とし、依頼元の Issue 番号とパスの番号を一致させる。

## 変更の概要

対象は、実行管理の中心（scripts/execution-state-core.py）である。
schema 9（試行）の仕組みと対になる形で、schema 10（恒常）の部品を足した。

- 受け入れ記録の確認（`validate_standing_acceptance`）。
設計文書の5.3の項目（依頼元の Issue、作業の識別と内容の改訂、仕様と判断の根拠、開始時点の対象コミット、書き込み範囲、受け入れ条件と必須の検証、検証の権威、採用済みの方針の同一性、所有者に残された判断、risk、ambiguity、Tier、backend、profile、検証の経路、候補の試行回数）を確認する。
方針の同一性は necessity-3 を要求し、許可の範囲は恒常の許可（設計4.2の範囲）と一致することを要求する。
所有者に残された判断の種類は、公開、権限や認証、データの削除や移行、その他の所有者に残された判断の4種類だけを受け付ける。
- 記録の形と読み直し照合（`standing_projection`、`standing_read_state`、`standing_fold`、`standing_append`）。
出来事の種類は試行と同じ11種類である。
記録のヘッダの種別は `delegated_write_standing_journal` とし、試行の記録と取り違えない。
独立レビューの受け取り（`validate_standing_review_receipt`）と検証の引き渡しの証明（`validate_standing_handoff_attestation`）は、試行の承認 ID の項目と照合を含まない形にした。
- 管理記録側の処理。
開始の登録（`control_register_standing_start`）は、開始の権利が既に使われていれば拒否し、開いている予約があれば拒否する。
開始位置の確認（`control_confirm_standing_position`）、開始時点の記録の確認（`control_confirm_standing_genesis`）、状態の同期（`control_sync_standing_execution`）、終わった実行の予約の終了（`control_close_terminal_standing_reservation`）を足した。
管理記録の実行の記録の確認（`control_validate_execution_entry`）は、schema 9 は試行の項目で、schema 10 は恒常の項目で確認するよう分けた。
あわせて、管理記録の書き出し（`trial_write_registry`）が schema 10 の記録（承認 ID を持たない）でも止まらないよう、承認 ID の参照を任意の項目として扱う形に変えた。
試行の記録への動きは変わらない。
- 開始と復旧（`standing_init`、`standing_complete_pending_start`、`standing_recover_reservation`）。
開始は、共通の判定（`necessity_policy_permissions` の standing_start）で necessity-3 が採用済みの場合だけ通す。
受け入れ記録の方針の同一性の digest が、提示した方針の digest と一致することを要求する。
所有者に残された判断に未決（pending）があれば拒否する。
書き込み範囲が検証の権威の範囲に触れれば拒否する。
他の複製で実行が進行中であれば拒否する（試行と同じ共通の確認を使う）。
- CLI に `standing-init`、`standing-record`、`standing-close-reservation` を足した。
- テストを5件足した（tests/validation_tools/execution_state_core.py の StandingDelegatedWriteTest）。
あわせて、集約の入口（tests/test-validation-tools.py）への登録と、シャード割り当て表（tests/validation-tools-assignment.json）への登録を行った。
  - `test_standing_acceptance_validation`: 受け入れ記録の形の確認と、許可の範囲の外の値（risk や ambiguity の high、Tier 2、範囲外の profile、検証の経路、necessity-2 の方針の同一性、不正な所有者判断、候補の試行回数の拡大）の拒否。
開始の権利の識別子が、作業の識別と内容の改訂から決まる固定の値であること。
  - `test_standing_init_refuses_necessity2_policy`: necessity-2 の方針では開始が拒否され、状態ファイルが作られないこと。
  - `test_standing_init_refuses_pending_owner_decision`: 所有者に残された判断が未決の受け入れ記録では開始が拒否されること。
  - `test_standing_init_refuses_policy_identity_mismatch`: 方針の同一性の digest が一致しない受け入れ記録では開始が拒否されること。
  - `test_standing_init_and_record_through_cli`: 開始から受け入れまでの生活環（予約、開始、作業の終了、候補の受け取り、独立レビュー、検証の引き渡し、適用の準備、終了、受け入れ）と読み直し照合。
同じ作業の同じ内容の開始の権利が二度は予約できないこと。
開いている実行がある間は別の作業も開始できないこと。
終了した後も開始の権利は復活せず、別の作業は開始できること。

## 互換性についての注意

- schema 8・9 の既存の記録の読み取りと照合の動きは変えていない。
- 方針ファイル（docs/agent/delegation-policy.json）の値は変えていない（necessity-2 のまま）。
schema 10 の開始が実際に可能になるのは、段階4で necessity-3 が採用された後である。

## 確認の結果

- 対象を絞った確認を行い、全体の確認は PR の CI に任せた。
  - 新しいテスト5件（StandingDelegatedWriteTest）が合格した。
  - 既存の試行テスト82件（DelegatedWriteTrialTest のすべて）が合格した（schema 8・9 の動きが変わっていないことの確認）。
  - 対象ファイル3件の Python の lint（scripts/lint-python.py を、この複製の .venv で実行）が合格した。
  - シャードの照合（tests/validation-tools-shard.py の --check-only）が合格した。
  - scripts/check-copier-template.py が合格した（配布側の固定対象ファイルに触れていないことの確認を含む）。

## この変更に含めないこと

- 公開はしない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
索引は生成して別途まとめて更新する決まりであるため。
- 配布側の固定対象ファイル（Issue #288）には触っていない。
変更は開発側の中心ファイルとテストと変更履歴だけである。
- schema 8・9 の新しい開始を止めるのは段階4で行う。
