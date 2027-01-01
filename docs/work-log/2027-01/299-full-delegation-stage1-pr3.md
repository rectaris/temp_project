# 定義の組み替え 段階1 PR-3: schema 8・9 の履歴照合の維持の確認

- Issue: [#299](https://github.com/rectaris/temp_project/issues/299)
- 完了日: 2027-01-01
- 記録の種別: 通常

## 決めたこと

- 共通の読み取り口 `read_state_with_digest` が schema 9 を専用の処理へ振り分けていない現在の形は、意図した形として記録する。
  そろえる作業は行わず、後の PR への申し送りもしない。
- 理由は次のとおりである。
  - PR-2 で足した schema 10 も、共通の読み取り口からは振り分けられていない。
    schema 10 の呼び出し側は、記録の schema の番号を確かめてから専用の読み取り `standing_read_state` を呼ぶ形であり、schema 9 の呼び出し側が `trial_read_state` を呼ぶ形とそろっている。
    共通の読み取り口が振り分けるのは schema 8 だけであり、これは番号つき計画の実行記録の読み取りが、もともと共通の読み取り口の側に置かれているためである。
  - 専用の読み取りは、共通の読み取り口には無い引数（管理記録の置き場所、保留中の出来事の識別子、途中の位置での読み取り）を受ける。
    振り分けを共通の読み取り口へ寄せるには、これらの引数の渡し方を含めたコードの変更が要り、この PR の範囲（コードの動きを変えない）を超える。
  - 今回の確認では、schema 9 と schema 10 のどちらも、共通の読み取り口へ渡すと拒否され、専用の読み取りでは照合できることを、実行テストで固定した。
    形を変える必要が出た場合は、その時点で別の作業として扱う。

## 材料についての制約

- 試行 [#225](https://github.com/rectaris/temp_project/issues/225) の終結済みの記録そのもの（状態ファイルと出来事の記録）は、リポジトリ内には無い。
  リポジトリ内にあるのは、受け入れ記録（docs/agent/delegated-write-trials/225-changelog-unreleased-221-224.json）と終結の記録（docs/work-log/2026-12/225-delegated-write-trial-closeout.md）だけである。
  実行状態と出来事の記録は、リポジトリの外の管理の置き場所に残る形であるためである。
- そのため、schema 9 の確認は、終結の記録に残る形（候補の受け取りまで進み、出来事5件目で方式の見直しによる中止として終結した形）を、テスト用の材料で作り直して行った。
  #225 の記録そのものの読み直しは、段階2の確認項目として残る。

## 変更の概要

触ったのはテストだけであり、コードの動きは変えていない。

- テストを3件足した（tests/validation_tools/execution_state_core.py の HistoryReplayTest）。
  あわせて、集約の入口（tests/test-validation-tools.py）への登録と、シャード割り当て表（tests/validation-tools-assignment.json）への登録を行った。
  - `test_schema8_history_replays_through_common_reader`: schema 8 の記録を作り、出来事を1件記録した後、共通の読み取り口で読み直して、保存された状態と一致することを確かめる。
    出来事の記録へ余分な行を足した場合は拒否されることも確かめる。
  - `test_schema9_closed_trial_history_replays`: schema 9 の試行を作り、#225 と同じ形（候補の受け取りまで進み、出来事5件目で方式の見直しによる中止として終結）で記録した後、専用の読み取りで、管理記録の中の位置との一致の確認を含めて読み直し、保存された状態と一致することを確かめる。
    終結により予約が閉じられていること、共通の読み取り口では拒否されること、出来事の記録へ余分な行を足した場合は拒否されることも確かめる。
  - `test_schema10_uses_the_same_dedicated_reader_shape`: schema 10 の記録が専用の読み取りで照合でき、共通の読み取り口では拒否されることを確かめる（上の決定の判断材料）。

## 確認の結果

- 対象を絞った確認を行い、全体の確認は PR の CI に任せた。
  - 新しいテスト3件（HistoryReplayTest）が合格した。
  - シャードの照合（tests/validation-tools-shard.py の --check-only）が合格した。
  - 対象ファイル2件の Python の lint（scripts/lint-python.py を、この複製の .venv で実行）が合格した。
  - scripts/check-copier-template.py が合格した。
  - git diff --check が合格した。

## この変更に含めないこと

- コードの動きは変えていない。
  実行管理の中心（scripts/execution-state-core.py）には触っていない。
- 方針ファイル（docs/agent/delegation-policy.json）の値は変えていない。
- 配布側の固定対象ファイル（Issue #288）には触っていない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
  索引は生成して別途まとめて更新する決まりであるため。
- 試行 #225 の記録そのものの読み直しは行っていない（上の「材料についての制約」を参照）。
  段階2の確認項目として残る。
