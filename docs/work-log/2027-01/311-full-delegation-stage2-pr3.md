# 定義の組み替え 段階2 PR-S2-3: 恒常の委任の候補の確認のテスト追加

- Issue: [#311](https://github.com/rectaris/temp_project/issues/311)
- 完了日: 2027-01-02
- 記録の種別: 通常

## 決めたこと

- 段階2の確認項目のうち、不足4（項目7の恒常側）と不足5（項目8の恒常側）への対応として、恒常の委任（schema 10）の候補の確認を確かめるテストを足す。
  コードの動きは変えない。
  確認の結果、拒否されるはずのものが拒否されないことが見つかった場合は、この作業では変更せず、別途判断へ出す扱いである。
- 今回の確認では、拒否されるはずのものが通ってしまう問題は見つからなかった。
  追加したテストは、想定どおり拒否されることを確かめて合格した。

## 変更の概要

- `tests/validation_tools/execution_state_core.py` の StandingDelegatedWriteTest へ、テスト4件を足した。
  - 不足5（項目8、開始）: 書き込み範囲に検証の権威にあたるパス（`scripts/mandatory-check.py`）を含めた受け入れ記録では、恒常の委任の開始が拒否され、状態のファイルが作られないこと。
    このパスは固定の振り分けで検証の権威に当たり、受け入れ記録が宣言する検証の権威の範囲には含まれないため、拒否は開始時の権威の確認によるものだけに切り分けられる。
  - 不足4（項目7、候補）: 書き込み範囲の外のパス（`scripts/escape.py`）を含む候補は、受け取りの時点で拒否され、候補が記録されないこと。
  - 不足5（項目8、候補）: 分類の確認を外した状態で開始した実行（分類を適用しなかった開始をまねたもの）でも、検証の権威にあたるパスを含む候補は受け取りの時点で拒否されること。
    候補のパスは書き込み範囲の中にあるため、拒否は権威の確認によるものだけに切り分けられる。
    試行側の対応するテストと同じ作りである。
  - 不足4（項目7、受け入れ）: 保護されたスクリプトを候補のパスへ名前の変更で移す候補は、受け入れの時点で拒否されること。
    名前の変更をまとめない形で数えると、受け入れ対象のコミットは範囲外の元のパスの削除も含むため、候補が示したパスとの違いとして拒否される。
    試行側の対応するテストと同じ形である。
- 新しいテスト4件を、シャード割り当て表（tests/validation-tools-assignment.json）へ登録した（shard-1、開始の拒否は15秒、候補の拒否は各15秒、受け入れの拒否は40秒）。
  集約の入口（tests/test-validation-tools.py）は StandingDelegatedWriteTest をすでに取り込んでおり、新しいテストはその取り込みで実行される。
  割り当て表と集約の照合が合格した（全体1094件）。

## 確認の結果

- 対象を絞った確認は合格した。
  - 新しいテスト4件を実行し、すべて合格した（約30秒）。
  - StandingDelegatedWriteTest の全体17件（既存13件と新しい4件）を実行し、すべて合格した（約82秒）。
  - 変更したテストファイルの文法の確認（py_compile）が合格した。
  - check-copier-template.py が合格した。
  - git diff --check が合格した。
- lint（scripts/lint-project-workflow.sh、.venv を有効化して実行）は、静的な検査の部分が合格し、テストファイルの部分は test-agent-eval.py の時点で止まった。
  残りのテストファイルはファイルごとに実行して結果を確認した。
  - lint の中で合格したもの: test-hooks.py、test-human-report.py、test-agent-model-profiles.py、test-copier-migration.py、test-copier-adoption.py、test-referent-contract.py、test-harness-comparison.py（通常と生成形）、test-harness-profiles.py。
  - 個別に実行して合格したもの: test-template-feedback.py、test-template-feedback-collection.py、test-development-direction.py（スキップ1件）、test-release-weight.py、test-stale-record-retirement.py、test-template-feedback-pipeline.py（REQUIRE_COPIER=1）。
  - tests/smoke.sh の --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - test-agent-eval.py（255件）は、不合格105件とエラー23件とスキップ2件だった。
    原因はすべて、この実行環境では bwrap が新しいルートへ proc をマウントできないこと（Operation not permitted）であり、PR-S2-1 と PR-S2-2 で記録した実行環境だけの問題と同じである。
    件数も前回までと変わらない。
  - test-text-hygiene.py（33件）は1件が不合格だった。
    不合格は、core.autocrlf を設定した一時リポジトリで、チェックアウトが行末を変換することを確かめるテストである。
    この環境の Git のラッパー（hatch-git）が設定を取り除くため変換が起きなかった。
    実行環境だけの問題であり、PR の CI では合格している。
  - test-verify-copier-update.py（96件）は1件が不合格だった。
    外部の clean filter を止めるテストであり、filter の設定が Git のラッパーに取り除かれるためである。
    実行環境だけの問題であり、PR-S2-1 で記録したものと同じである。
- tests/smoke.sh の全体実行は、parent authority の材料の時点で止まった。
  この環境のファイルシステム（overlay）では、配置の確認が「relevant attachment is stacked or shadowed」と判定するためであり、PR-S2-1 で記録した実行環境だけの問題と同じである。
  この変更はテストだけであり、その時点で実行される内容には触れていない。
- 集約テストの全体実行は、ユーザーの決定（2027-01-02）により、この VM では行わない。
  全体の確認は PR の CI に任せる。

## この変更に含めないこと

- コードの動きの変更は無い。
  対象はテストと割り当て表と、この完了記録だけである。
- 配布側の固定対象ファイル（PR #289 で固定した10ファイル）には触っていない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
  索引は生成して別途まとめて更新する決まりであるため。
- マージは行わない。
  段階2の次の作業単位（PR-S2-4）は、この PR が main へ入ってから、その先頭を土台に作る。
