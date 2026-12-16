# finalize-labels が、名前付けを阻む未解決の unknown を拒否するようにする

- Issue: [#162](https://github.com/rectaris/temp_project/issues/162)
- プルリクエスト: [#163](https://github.com/rectaris/temp_project/pull/163)
- 完了日: 2026-12-16
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- calc-sapo の先行追加（PR #45 レビュー対応）を逐語移植せず、一般化した形で取り込むことにした。理由: 3行をそのまま入れると、既存テスト `test_preserves_unknown_and_blocks_its_label` が固定する「名前付け不可の referent しかいない契約では finalize が成功し、advisory 契約を分からないまま閉じられる」という意味づけが壊れるため。一般化は所有者が 2026-12-16 に承認した。
- 止める条件は「blocking unknown（`blocks_naming: true` の未解決 unknown）が残り、かつ `naming_decision == "label"` の referent が1件以上あるとき」とした。エラーメッセージは配布先と同じ文字列 `naming-blocking unknowns remain` を保ち、配布先の回帰テストと採用検査（grep）がそのまま通るようにした。

## 変更の概要

- root 版 `scripts/referent-contract.py` と template 版 `template/.project-agent-workflow/scripts/referent-contract.py` の `command_finalize_labels` へ、一般化した検査を同じ内容で追加した。
- `tests/test-referent-contract.py` へ、配布先テストを unittest 形式へ書き換えた2件（blocking＋label で失敗し状態不変／nonblocking＋label で成功）を追加した。既存の preserves テストは変更していない。

## 検証結果

- 行った検証（コマンド）:
  - `python3 tests/test-referent-contract.py`
  - `python3 scripts/check-copier-template.py`（新規 clone のファイルモード環境現象は Git 索引どおり 755 へ戻して解消したうえで実行）
  - Ruff 0.15.7 本体を `tools/python-quality/ruff.toml` の設定で対象3ファイルへ実行（`lint-python.py` はこの VM の Python 環境に Ruff が無いため、同じ設定で本体を実行して代替）
  - `git diff --check`
- 結果:
  - テストは既存17件＋新規2件の全19件が合格した。一般化の3条件（blocking＋label→失敗／nonblocking→成功／label 無し→従来どおり成功＝preserves テスト）を通しで確認した。
  - テンプレート検査、Ruff、`git diff --check` はいずれも合格した。
- CI: https://github.com/rectaris/temp_project/pull/163 の CI を参照
- 行っていない検証と、その理由: 全体スイートと smoke は CI へ委任した（対象を絞った事前検証の進め方による）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: referent contract を使う全プロジェクトの `finalize-labels`。blocking unknown を残したまま label を確定していた運用は今後止まる（それが本来の意味づけ）。
- 戻す方法: このプルリクエストを revert する。root 版と template 版は同一の追加のため、片方だけを戻すと同一性テストが落ちる。

## 残件

- calc-sapo 側の差異は、この変更が次のリリースへ入った後、配布先の通常の Copier 取り込みで消える。扱いは calc-sapo Issue #78（https://github.com/rectaris/calc-sapo/issues/78）で追う。
