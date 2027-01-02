# 定義の組み替え 段階2 PR-S2-4: 検証の引き継ぎの確認のテスト追加

- Issue: [#313](https://github.com/rectaris/temp_project/issues/313)
- 完了日: 2027-01-02
- 記録の種別: 通常

## 決めたこと

- 段階2の確認項目のうち、不足6（項目9）と不足7（項目10）への対応として、検証の引き継ぎの確認を確かめるテストを足す。
  コードの動きは変えない。
  確認の結果、拒否されるはずのものが拒否されないことが見つかった場合は、この作業では変更せず、別途判断へ出す扱いである。
- 今回の確認では、拒否されるはずのものが通ってしまう問題は見つからなかった。
  追加したテストは、想定どおり拒否されることを確かめて合格した。
- 不足7（項目10）のテストの形は、実施計画の想定どおり、引き継ぎの証拠へ CI の結果にあたる値を入れる形にした。
  CI の結果を入力として渡す入口自体が無いため、入口の不在そのものではなく、引き継ぎの記録の時点で代替が受け付けられないことを確かめる。

## 変更の概要

- `tests/validation_tools/execution_state_core.py` へ、テスト3件を足した。
  - 不足6（項目9、恒常側）: StandingDelegatedWriteTest へ、別の差分を検証した証明を引き継ぎへ出すと拒否されるテストを足した。
    証明そのものは正直に別の差分の検証を報告しており、証拠と証明は一致している。
    受け取った候補と証明が結び付かないことだけが拒否の理由になる形である。
    拒否の後、引き継ぎが記録されていないことも確かめる。
  - 不足6（項目9、試行側）: DelegatedWriteTrialTest へ、同じ形のテストを足した。
    試行側でこれまで確かめていたのは、前の候補の引き継ぎの使い回しと、文書が無い場合と、文書と証拠が違う場合であり、検証の対象そのものが候補と直接ずれた引き継ぎは確かめていなかった。
  - 不足7（項目10、恒常側）: StandingDelegatedWriteTest へ、CI の結果では必須検証の代わりにならないことを確かめるテストを足した。
    形は2つである。
    認められた経路の証明の文書が無いまま、結果の宣言だけを引き継ぎへ出すと拒否されること。
    証明の文書があっても、報告された結果が CI のジョブ（ci-gate、validate-tests-tools）であり、受け入れ記録の検証のコマンドではない場合は拒否されること。
    どちらの拒否の後も、引き継ぎが記録されていないことを確かめる。
- 新しいテスト3件を、シャード割り当て表（tests/validation-tools-assignment.json）へ登録した（shard-1、各20秒）。
  集約の入口（tests/test-validation-tools.py）は両方のテストクラスをすでに取り込んでおり、新しいテストはその取り込みで実行される。
  割り当て表と集約の照合が合格した（全体1097件）。

## 確認の結果

- 対象を絞った確認は合格した。
  - 新しいテスト3件を実行し、すべて合格した（約110秒）。
  - StandingDelegatedWriteTest の全体19件（既存17件と新しい2件）を実行し、すべて合格した（約208秒）。
  - 試行側の近くの既存テスト4件（開始から受け入れまでの通し、候補の直しの往復、名前の変更の受け入れ拒否、権威にあたる候補の拒否）を実行し、すべて合格した（約90秒）。
  - 変更したテストファイルの文法の確認（py_compile）が合格した。
  - check-copier-template.py が合格した。
  - git diff --check が合格した。
- lint（scripts/lint-project-workflow.sh、.venv を有効化して実行）は、静的な検査の部分が合格し、テストファイルの部分は test-agent-eval.py の時点で止まった。
  残りのテストファイルはファイルごとに実行して結果を確認した。
  - lint の中で合格したもの: test-hooks.py、test-human-report.py、test-agent-model-profiles.py、test-copier-migration.py、test-copier-adoption.py、test-referent-contract.py、test-harness-comparison.py（通常と生成形）、test-harness-profiles.py。
  - 個別に実行して合格したもの: test-template-feedback.py、test-template-feedback-collection.py、test-development-direction.py（スキップ1件）、test-release-weight.py、test-stale-record-retirement.py、test-template-feedback-pipeline.py（REQUIRE_COPIER=1）。
  - tests/smoke.sh の --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - test-agent-eval.py（255件）は、不合格105件とエラー23件とスキップ2件だった。
    原因はすべて、この実行環境では bwrap が新しいルートへ proc をマウントできないこと（Operation not permitted）であり、PR-S2-1 から PR-S2-3 で記録した実行環境だけの問題と同じである。
    件数も変わらない。
  - test-text-hygiene.py（33件）は1件が不合格だった。
    Git のラッパー（hatch-git）が一時リポジトリの設定を取り除くため、行末の変換が起きなかった。
    実行環境だけの問題である。
  - test-verify-copier-update.py（96件）は1件が不合格だった。
    外部の clean filter の設定が Git のラッパーに取り除かれるためである。
    実行環境だけの問題であり、PR-S2-1 で記録したものと同じである。
- tests/smoke.sh の全体実行は、parent authority の材料の時点で止まった。
  この環境のファイルシステム（overlay）では、配置の確認が「relevant attachment is stacked or shadowed」と判定するためであり、PR-S2-1 と PR-S2-3 で記録した実行環境だけの問題と同じである。
- 集約テストの全体実行は、ユーザーの決定（2027-01-02）により、この VM では行わない。
  全体の確認は PR の CI に任せる。

## この変更に含めないこと

- コードの動きの変更は無い。
  対象はテストと割り当て表と、この完了記録だけである。
- 配布側の固定対象ファイル（PR #289 で固定した10ファイル）には触っていない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
  索引は生成して別途まとめて更新する決まりであるため。
- マージは行わない。
  この PR が main へ入ると、段階2の作業単位はすべてそろう。
