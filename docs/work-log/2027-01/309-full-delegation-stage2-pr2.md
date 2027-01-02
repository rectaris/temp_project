# 定義の組み替え 段階2 PR-S2-2: 別の複製からの重ねての開始の拒否のテスト追加

- Issue: [#309](https://github.com/rectaris/temp_project/issues/309)
- 完了日: 2027-01-02
- 記録の種別: 通常

## 決めたこと

- 段階2の確認項目のうち、不足3（項目6）への対応として、別の複製からの重ねての開始の拒否を確かめるテストを足す。
  コードの動きは変えない。
  確認の結果、拒否されるはずのものが拒否されないことが見つかった場合は、この作業では変更せず、別途判断へ出す扱いである。
- 今回の確認では、拒否されるはずのものが通ってしまう問題は見つからなかった。
  追加したテストは、想定どおり拒否されることを確かめて合格した。

## 変更の概要

- `tests/validation_tools/execution_state_core.py` の StandingDelegatedWriteTest へ、テスト1件を足した。
  - 1つの管理記録を2つの複製で共有する。
    最初の複製で恒常の委任（schema 10）を開始した後、別の複製から同じ作業を同じ内容で開始しようとすると拒否され、状態のファイルが作られず、別の複製の実行の記録も管理記録へ残らないこと。
    最初の複製の開始の権利の予約は、開いたまま残ること。
  - あわせて、最初の複製の実行を終結させた後でも、別の複製から同じ作業を再び開始できないことを確かめた。
    この場合は、開始の権利がすでに使われていることが拒否の文言に含まれることを確かめる。
    これにより、拒否が「開いている実行があるため」だけではなく、開始の権利そのものが別の複製で復活しないことまで切り分けている。
  - 準備の道具（register_control、cli、standing_init）へ、操作する複製を選ぶ引数を足した。
    既存の呼び出しの動きは変えていない。
- 新しいテスト1件を、シャード割り当て表（tests/validation-tools-assignment.json）へ登録した（shard-1、15秒）。
  集約の入口（tests/test-validation-tools.py）は StandingDelegatedWriteTest をすでに取り込んでおり、新しいテストはその取り込みで実行される。
  割り当て表と集約の照合（tests/validation-tools-shard.py shard-1 の --check-only）が合格した。

## 確認の結果

- 対象を絞った確認は合格した。
  - 新しいテスト1件を実行し、合格した（約13秒）。
  - StandingDelegatedWriteTest の全体13件（既存12件と新しい1件）を実行し、すべて合格した（約50秒）。
  - 変更したテストファイルの文法の確認（py_compile）が合格した。
  - check-copier-template.py が合格した。
  - git diff --check が合格した。
- lint（scripts/lint-project-workflow.sh、.venv を有効化して実行）は、静的な検査の部分が合格した。
  テストファイルの部分は、ファイルごとに実行して結果を確認した。
  - test-hooks.py（299件）、test-human-report.py（14件）、test-agent-model-profiles.py（19件）、test-copier-migration.py（32件）、test-copier-adoption.py（13件）、test-referent-contract.py（19件）、test-harness-comparison.py（113件と生成形6件）、test-harness-profiles.py（18件）、test-template-feedback.py（33件）、test-template-feedback-collection.py（35件）、test-development-direction.py（31件、スキップ1件）、test-release-weight.py（8件）、test-stale-record-retirement.py（59件）、test-template-feedback-pipeline.py（REQUIRE_COPIER=1、1件）は合格した。
  - tests/smoke.sh の --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - test-agent-eval.py（255件）は、不合格105件とエラー23件とスキップ2件だった。
  原因はすべて、この実行環境では bwrap が新しいルートへ proc をマウントできないこと（Operation not permitted）であり、PR-S2-1 で記録した実行環境だけの問題と同じである。
  - test-text-hygiene.py（33件）は1件が不合格だった。
  不合格は、core.autocrlf を設定した一時リポジトリで、チェックアウトが行末を変換することを確かめるテストである。
  この環境の Git のラッパー（hatch-git）が設定を取り除くため変換が起きなかった。
  実行環境だけの問題である。
  - test-verify-copier-update.py（96件）は、まとめて実行した回では不合格1件、個別に実行し直した回では不合格4件とエラー9件だった。
  原因は、システムの Git が --no-lazy-fetch に対応していないことと、外部の clean filter の設定が上のラッパーに取り除かれることであり、いずれも実行環境だけの問題である。
- tests/smoke.sh の全体実行は合格した。
  この実行の shell では copier の命令が見つからなかったため、生成されたプロジェクトの smoke はスキップされた。
- 集約テストについては、ユーザーの決定（2027-01-02）により、この VM での全体実行はここで止め、今後の確認は対象を絞った確認と lint と smoke までに留め、全体の確認は PR の CI に任せる。
  - 決定が出る前に直列で実行した shard-1（62件）は、すべて合格した。
  新しいテストは shard-1 に含まれており、この中でも合格している。
  - shard-2 と shard-3 は実行の途中で止まり、結果は出ていない。
  shard-4 から shard-6 は実行していない。
  - 集約テストの全体（1090件）の確認は、PR の CI に任せる。

## この変更に含めないこと

- コードの動きの変更は無い。
  対象はテストと割り当て表と、この完了記録だけである。
- 配布側の固定対象ファイル（PR #289 で固定した10ファイル）には触っていない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
  索引は生成して別途まとめて更新する決まりであるため。
- マージは行わない。
  段階2の次の作業単位（PR-S2-3）は、この PR が main へ入ってから、その先頭を土台に作る。
