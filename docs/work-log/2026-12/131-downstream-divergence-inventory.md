# Issue #131: 配布先の乖離棚卸しコマンド

- Issue: [#131](https://github.com/rectaris/temp_project/issues/131)
- プルリクエスト: [#153](https://github.com/rectaris/temp_project/pull/153)
- 完了日: 2026-12-16
- 結果: 棚卸しコマンドの実装まで完了（マージはユーザー）
- 記録の種別: 通常

この記録は、Issue #131 の実装段階（棚卸し手段の用意）だけを対象とします。
段階1（調査と設計）は、このリポジトリ外の作業記録（`~/workspace/dev/work/issue131/INVESTIGATION.md` と `DESIGN.md`）にあります。
各配布先の差異を実際にそろえる作業は、各配布先の統一 Issue（calc-sapo #78、gakumasu-timeline #18、curiretas-gakumas-portal #12、curiretas-account #5）で行います。

## 決めたこと

- 検出手段は、既存の基準確認・更新検証器の拡張ではなく、テンプレート側の独立した棚卸しコマンドとした。
  理由は、基準確認は「候補版へ更新できるか」の合否、更新検証器は「更新結果が安全か」の門番であり、どちらも止める判定の道具であるため。
  棚卸しは止めない道具であり、混ぜると意図的な差異まで失敗として扱うことになる。
- 差異は失敗にしない。
  終了コードは「全配布先の照合が完了したか」だけで決まる（0=完了、1=いずれかが照合できなかった、2=呼び出し側の入力不備。基準確認の流儀に合わせた）。
- 差異の扱いの基本はテンプレートにそろえることとし、記録は配布先の文書ファイルではなく配布先の Issue に置く（2026-12-16 のユーザー決定）。
  実際に起きている問題への仕方ない対処だけは、理由と見直し条件を書いて Issue を開いたままにし、解消したらそろえて閉じる。
  この進め方の正本は、配布先へ管理対象として配られる `SPEC_COPIER_ADOPTION.md` の節に置いた。
- 棚卸しコマンドは Issue を自動作成しない。
  自動作成は GitHub への outward な操作で、重複起票の恐れがあるため、自動化には別途の判断と承認を要する。
  代わりに一覧の各差異へ、対応する個別 Issue のリンクが供給されているかを示し、無い差異は「未対応」と数える。
  リンクは `--issue-links` の JSON（配布先 id → パス → URL）で供給する。
- この道具は失敗を出す検証ではなく棚卸しである。
  Issue #125（検証まわりの簡素化の棚卸し）で検証の道具を数えるときは、この区別で参照されたい。

## 変更の概要

- `scripts/inventory-downstream-divergence.py` を新規追加した。
  配布先ごとに、answers を使って Copier で描画した結果と配布先の実ファイルを比べる。
  描画に Copier 本体を使うため、jinja 描画対象（配布先ごと6件）も比べられ、条件付き未出荷（例: `ci_autofix_mode: disabled` の workflow の不在）は「条件付き」と「未説明」を分けて出せる。
  比較は2層（層A=取り込み済み版、層B=候補版。既定の候補は最新のリリースタグ）で、状態は一致／内容差異／不在（条件付き未出荷）／不在（未説明）／テンプレートに無い／無視され未追跡（参考表示のみ）の6区分。
  無視され未追跡は Issue #134 の検出領域であり、再実装せず参考表示に留めた。
  追跡済みファイルのモードはファイルシステムではなく Git 索引から読む。
  理由は、チェックアウトのファイルモードが実行環境の umask を含み、Git が保持していない差異を報告してしまうためである。
  出力は Markdown と JSON の2形式で、冒頭に配布先ごとの集計と統一 Issue への対応表を含む。
  `field_overrides`（`.codex/agents/*.toml` の欄単位の管理）は第1版では対象外とし、出力にその旨を明記した。
- `docs/downstream-baselines.yaml` の各配布先へ任意項目 `unification_issue` を追加した。
  基準確認の読み込みは既知の項目だけを読むため、この追加は基準確認を壊さない（テストで確認）。
- `template/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md` に「Handling Divergence From The Template」の節を追加した。
- `scripts/project_workflow/copier_inventory.py` の決定的目録（SOURCE_REQUIRED）へ新規スクリプトを登録した。
  この登録は検証ツール区分表（tests/validation-tools-assignment.json）には触れない。
  区分表は tests/validation_tools 配下のテストだけを対象とするためであり、Issue #141 の作業面との重なりは無いことを確認した。
- テストは新規ファイルを作らず、`tests/test-verify-copier-update.py` に `DownstreamDivergenceInventoryTest`（8件）を追加した。
  状態区分6種の再現、モード差異、無視され未追跡が未対応に数えられないこと、目録の読み取り、確定記録の統一 Issue リンク、差異があっても終了コード0であること、リンク供給で未対応が解けること、描画失敗時は終了コード1で blocked になることを確認する。
- 所有権目録の読み取りとパターン照合は、更新検証器（`scripts/validate-copier-update.py`）の部品を複製した。
  理由は、検証器は配布先へ配られる生成ファイルであり、テンプレート側のコマンドから取り込むと生成パスへの結合が生じるためである。
- 触れていないもの: `scripts/validate-copier-update.py` と template 鏡写し、`scripts/verify-downstream-baselines.py` と検証スキル、`copier.yml`、`ownership.yaml`、配布先4件のリポジトリのファイル。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.test-verify-copier-update.DownstreamDivergenceInventoryTest`（新規8件）
  - `python3 -m unittest tests.test-verify-copier-update.DownstreamBaselineTest`（既存20件。`unification_issue` 追加が基準確認を壊さないことの確認を含む）
  - `python3 tests/test-verify-copier-update.py`（ファイル全体93件）
  - `python3 scripts/check-copier-template.py`
  - Ruff（リポジトリの ruff.toml、対象3ファイル）
  - `git diff --check`、`python3 -m py_compile`（変更した Python ファイル）
  - 実地の試行: 段階1の調査用 clone 4件に対して棚卸しを実行（Copier 9.19.1 の環境で描画を含む全経路）
- 結果:
  - 新規8件と基準確認の既存20件は合格した。
  - ファイル全体93件では1件が失敗した。
    失敗は `test_external_clean_filter_is_blocked_without_execution`（期待する終了コード2に対して0）で、変更前の状態でも同じテストが同じ形で失敗することを対象テスト単独の再実行で確認した。
    このため、この変更による失敗ではなく、この VM の環境に由来する既存の失敗として扱い、全体の判定は CI に委ねる（Issue #134 の段階3でも同じ失敗が記録されている）。
  - `check-copier-template` は合格した。
    新規 clone 直後はファイルモードの環境現象で落ちたが、Git 索引どおりのモードへ戻すと合格した（リポジトリの既知の扱い）。
  - 実地の試行では、調査結果と一致する差異が出た（calc-sapo の内容差異3件、portal と account は差異0件、4件とも条件付き未出荷1件）。
    加えて timeline で、バイト比較では見えなかったモードだけの差異が1件見つかった（`.project-agent-workflow/scripts/human-report.py`。内容はバイト同一で、timeline の Git 索引では 100644、テンプレートでは 100755）。
    これは調査の未確認事項ではなく、モードも比べる設計が新たに見つけた差異であり、timeline の統一 Issue #18 で扱う対象である。
  - 着手時点（2026-12-16）で temp_project の open PR は無く、Issue #141・#125 の進行中 PR との変更ファイルの重なりは無い。
- 行っていない検証と、その理由: 全体スイートはローカルで実行していない。
  リポジトリの検証方針（対象を絞ったローカル確認と、全体は PR の CI）に従った。
  `scripts/lint-python.py` のラッパーは、この VM の Python 環境に Ruff が入っていないため直接は使えず、同じ設定ファイルと規則で Ruff 本体を実行して代替した。
