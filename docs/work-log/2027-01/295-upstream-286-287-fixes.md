# Issue #286・#287 の修正: 正式な移行への横断確認の適用と、保留ペイロードの保存先への試行の識別子の追加

- Issue: [#295](https://github.com/rectaris/temp_project/issues/295)（作業単位）、[#286](https://github.com/rectaris/temp_project/issues/286)、[#287](https://github.com/rectaris/temp_project/issues/287)
- 完了日: 2027-01-01
- 記録の種別: 通常

## 決めたこと

- この修正は、所有者の判断2（2027-01-01、選択肢A: 静的な検査は増やさず、確認処理の共通化と、実行テストへの比較事例の追加で対応する）の実施である。
対象は、試行の仕組みの繰り返しの指摘のうち、確認処理の共通化で防げる種類（呼ぶべき確認の欠落、キーや保存先の構成要素の不足）である。
- 実施の順序は、状態ファイル（FULL-DELEGATION-IMPLEMENTATION-STATE.md）の「実施の順序」に従い、PR-1 の次、schema 10 を足す PR-2 より前である。
schema 8・9 の土台の欠けを直してから schema 10 を足すためである。

## 変更の概要

- Issue #286（正式な移行の経路が、他の複製の実行状態の確認を呼ばない）への対処は、実行管理の中心（scripts/execution-state-core.py）の `execution_control_migrate` である。
  - 通常の開始（`trial_init`）と開始の復旧（`trial_complete_pending_start`）が使う共通の確認 `trial_require_no_active_execution_in_any_clone` を、正式な移行でも呼ぶようにした。
  - 呼ぶ位置は、制御レコードのロックを保持し、最新の記録を読んだ後、移行の準備や試行の登録の前である。
既存のレコードへ移行する分岐と、レコードを新しく作る分岐の両方に置いた。
新しいレコードを作る分岐では、作った直後の記録に対して確認する（作った複製自身はすでに記録へ対応付けられているため、その複製の未完了の schema 8 実行も止められる）。
  - 完了済みの移行の再実行（結果の報告だけを行う経路）は、試行を登録しないため、確認の対象にしていない。
- Issue #287（保留ペイロードの保存先が操作／イベント ID だけで決まる）への対処は、同じ中心ファイルの保留ペイロードの保存先を決める処理である。
  - `control_pending_payload_path` が、試行の識別子（run ID）を必須の引数 `scope` として取るようにし、保存先を scope と操作 ID の組から決めるようにした。
  - 保存（`control_write_pending_payload`）、読み取り（`control_read_pending_payload`）、保持の確認（`control_retained_pending_payload`）、削除（`control_delete_pending_payload`）のすべてが、同じ規則を使う。
呼び出し側はすべて、その操作が属する試行の run ID を渡す（試行の開始のペイロードは、その試行の run ID。イベントのペイロードは、記録対象の試行の run ID）。
- 比較事例のテストを2件足した（tests/validation_tools/execution_state_core.py の DelegatedWriteTrialTest）。
あわせて、新しいテスト2件をシャード割り当て表（tests/validation-tools-assignment.json）へ登録した。
  - `test_migration_refuses_schema8_execution_active_in_another_clone`: 別の複製で schema 8 の実行が進行中の状態では、正式な移行が拒否され、移行の記録も試行の登録も残らないこと。
その実行が受け付け済み（accepted）になると、同じ移行が完了すること。
  - `test_pending_payload_paths_are_scoped_per_trial`: イベント ID が同じで試行が違う場合に保存先が重ならないこと。
一方の試行の保留ペイロードが残っていても、他方の試行の保存が拒否されないこと。
削除は自分の試行の保存先だけを消すこと。
- 既存のテストのうち、保留ペイロードの処理を直接呼んでいた10か所を、新しい引数（scope）に合わせて更新した。
いずれも対象の試行の run ID（`trial-run-1`）を渡す形である。

## 互換性についての注意

- 保存先の決め方が変わるため、この変更より前に中断された保留操作のペイロードは、新しい保存先では見つからない。
見つからない場合は「保留ペイロードが無い」として止まる側の扱いであり、別の内容を取り違えることはない。
- 現在、進行中の試行は無い（試行 #225 は終了済みである）ため、この変更で影響を受ける実在の保留操作は無い。

## 確認の結果

- 対象を絞った確認を行い、全体の確認は PR の CI に任せた。
  - 新しいテスト2件と、近傍の既存テスト5件（保留操作の完了と再開、保持されたペイロードの再利用、移行の登録、別の試行がある場合の移行の拒否）が合格した。
  - 保留・移行・開始に関係するテスト31件（名前に対象の語を含む DelegatedWriteTrialTest のテスト）が合格した。
  - 対象ファイル2件の Python の lint（scripts/lint-python.py を、この複製の .venv で実行）が合格した。
  - シャードの照合（tests/validation-tools-shard.py の --check-only）が合格した。
  - scripts/check-copier-template.py が合格した（配布側の固定対象ファイルに触れていないことの確認を含む）。

## この変更に含めないこと

- 公開はしない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
索引は生成して別途まとめて更新する決まりであるため。
- 配布側の固定対象ファイル（Issue #288）には触っていない。
変更は開発側の中心ファイルとテストだけである。
- 方針ファイル（docs/agent/delegation-policy.json）の値は変えていない。
