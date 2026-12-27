# 受け皿の軽い形への移行 段階3: 検証の権威の保護範囲の算出を外し、終結の区分を足す

- Issue: [#244](https://github.com/rectaris/temp_project/issues/244)
- プルリクエスト: [#247](https://github.com/rectaris/temp_project/pull/247)
- 完了日: 2026-12-27
- 結果: 実装が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 進め方は、所有者の決定（2026-12-27、判断M は軽い形へ設計し直す、判断N は配置の確認を水準3にする、判断O は進行中の試行を「方式の見直しによる中止」として正式に終結させる）に従う。
  この記録は、移行の設計（DELEGATED-WRITE-VESSEL-LIGHT-MIGRATION-DESIGN.md）の段階3の実施記録である。
- 外す対象は、試行（schema 9）に閉じた部分へ限った。
  計画側（schema 8）の記録の同一性と、レビューの修復の配置の確認は、今回の対象に含めない（段階2で記録した既知の非対称のまま）。
- 既存の試行の受け入れ記録は変えない。
  規則の識別子が変わるため、既存の受け入れ記録（旧い識別子で固定されたもの）は新しい開始では使えない。
  終結の経路では受け入れ記録の再検証は行われないため、進行中の試行の終結には影響しない。

## 変更の概要

- `scripts/execution-state-core.py` を変更した（生成元側の対応ファイル `template/.project-agent-workflow/scripts/execution-state-core.py` へも同じ変更を入れた）。
  - 到達可能性の走査を外した。
    `trial_authority_floor` と `trial_authority_floor_covers` と、走査に使う定数（開始点の一覧、参照の形、走査の大きさの上限）を削除した。
    試行の開始時と候補の受け取り時の判定は、固定された分類（`trial_authority_classified` の共通の選択子）と、受け入れ記録が宣言した範囲だけになった。
  - 規則の識別子を `mandatory-validation-fixed-scope-v1` へ変えた。
    今後の試行の受け入れ記録は新しい識別子を使う。
  - 結び付きの項目 `validation_authority_floor_digest` は、形式の互換のために残した。
    今後の試行では、固定された分類の定義（対象の一覧、基底名、名前の形）から計算した要約値（`trial_authority_fixed_scope_digest`）を入れる。
    候補の受け取り時に、開始時の土台から走査を再計算して要約値を比べる確認は無くなった。
  - 終了の出来事（delegated_attempt_closed）の結果に、新しい値 `aborted_scheme_redesign`（方式の見直しによる中止）を足した。
    証拠は結果と理由の文章を持つ（他の結果の証拠の形は変えていない）。
    生きている試行の試行中（開始済みで未完了）がある場合と、内容の失敗の診断が止めている間は、この終結も拒否する。
    この結果は終了として扱う（`trial_terminal` に含める）。
    承認の消費は戻らない（予約は終結と同時に閉じられ、現在実行からは外れる）。
- 仕様へ明記した。
  - `docs/agent/SPEC_EXECUTION_STATE.md` と `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md`: 保護範囲は固定された分類と宣言された範囲だけであり、到達可能性の走査では広げないこと、開始の記録に固定されるのは分類の定義そのものの要約値であること、終結の結果に `aborted_scheme_redesign` があり、証拠は結果と理由の文章を持ち、終了として扱われ承認の消費は戻らないことを書いた。
- テストを直した。
  - `test_trial_authority_classifier_and_fixed_scope_digest`: 分類の判定は従来どおり、固定された分類の定義の要約値が安定し、開始の記録にその値が入ること（旧 `test_trial_authority_floor_and_classifier` の到達範囲の部分は削除）。
  - `test_trial_init_admits_write_scope_under_reached_directory`: 必須検証が列挙するフォルダの下の新しいファイルは、分類にも宣言にも含まれないため、開始が受け付けること（旧 `test_trial_init_refuses_write_scope_under_reached_directory`）。
  - `test_trial_candidate_admits_path_under_reached_directory`: 同じパスの候補が受け取られること（旧 `test_trial_candidate_refuses_path_under_reached_directory`）。
  - `test_trial_init_refuses_write_scope_touching_authority`: 分類で守られるパスの拒否は従来どおり、必須検証が到達するだけのパスの開始は受け付ける形へ直した。
  - `test_trial_candidate_refuses_authority_path_beyond_declared_scope`: 開始時の分類の無効化の模擬から、到達範囲の模擬を外した（候補側の分類の判定は従来どおり）。
  - `test_trial_fold_scheme_redesign_closure` を足した: 理由の無い中止の終結は拒否されること、他の結果へ理由を付けると拒否されること、理由のある中止の終結が終了として扱われ、その後に受け入れも新しい試行の予約もできないこと。
  - 到達範囲そのものを対象にした `test_trial_authority_floor_pins_reached_directories` は削除した。
  - テストの配分表（tests/validation-tools-assignment.json）の登録名を、新しいテスト名へ直し、削除した1件を外し、新しい1件を足した（区分と秒数は従来どおり）。

## 検証結果

- 行った検証（コマンド）:
  - 対象のテスト9件（分類と固定された分類の要約値、到達するフォルダの下の開始と候補、権威に触れる書き込み範囲、宣言を超える候補、新しい終結の区分、受け入れ記録の検証、通常の完了と修正の往復）
  - `python3 -m unittest` で `DelegatedWriteTrialTest` のクラス全体
  - `python3 scripts/check-copier-template.py`
  - `python3 tests/validation-tools-shard.py --check-only shard-2`
  - 仕様の別名の検査（SpecificationAliasTest）
- 結果:
  - 対象のテスト9件は合格した。
  - 試行のクラス全体（54件）は合格した。
  - そろい方の検査と、配分表の照合は合格した。
  - 仕様の別名の検査も合格した。
  - クラス全体の合否は CI で確定する。
- 確認した版: このプルリクエストの先頭コミット
- 行っていない検証と、その理由:
  - 必須検証2件（scripts/lint-project-workflow.sh と tests/smoke.sh）の全体実行は、この VM では実行環境の事前確認が通らないため行っていない。全体の確認は CI で行う。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 試行（schema 9）の開始の受け付け、候補の受け取りの判定、試行の終結。
  計画側（schema 8）は変えていない。
  検証の仕組み自体を変える作業は、固定された分類に触れるため、従来どおり候補の時点で拒否される。
- 戻す方法: このプルリクエストを revert する。

## 残件

- 段階4（採用の指定）は、Issue #244 の段階として続く。
- 試行（Issue #225）の終結の実施は、段階4の後に行う。
