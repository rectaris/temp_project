# Issue #134 段階3: 無視された管理対象ファイルの検出

- Issue: [#134](https://github.com/rectaris/temp_project/issues/134)
- プルリクエスト: [#151](https://github.com/rectaris/temp_project/pull/151)
- 完了日: 2026-12-16
- 結果: 段階3の実装まで完了（Issue #134 は段階4が残るため閉じない）
- 記録の種別: 通常

この記録は、Issue #134 の段階3（テンプレート側の対処の実装）だけを対象とします。
段階1（原因の特定）と段階2（対処の設計）は、このリポジトリ外の作業記録（`~/workspace/dev/work/issue134/STATE.md` と `DESIGN.md`）にあります。
段階4（gakumasu-timeline への取り込み）は別プルリクエストで行います。

## 決めたこと

- 原因（段階1で確定）: gakumasu-timeline のプロジェクト所有 `.gitignore` 33行目 `.github/**.md` が、Copier が生成した `.github/pull_request_template.md` を無視していた。
  ファイルは生成されていたが `git status` に現れず、更新コミットに入らなかった。
  当時の検証器は未追跡ファイルを `--exclude-standard`（無視ファイルを除外）で走査していたため検出できなかった。
- 対処（段階2で設計し、ユーザーが確認）: 更新後の検証器に検出を1つ追加する。
  理由は、更新ラッパーと copier.yml の `_migrations` が必ず呼ぶため、新しい版への最初の更新から効くためである。
  採用確認（旧配置からの1回限りの移行用）には置かない。
- 検出時は警告でなく不合格とする。
  理由は、今回の事象自体が「生成はされていたが誰も気づかなかった」形であり、警告は同じ失敗の形になるためである。
- 自動復元はしない。
  理由は、検証器の既存検査はすべて読み取り専用であり、`.gitignore` はプロジェクト所有で、テンプレート側の自動編集は所有権モデルに反するためである。
- timeline の `.gitignore` 33行目の扱いは、行の削除とする（段階4、ユーザーが 2026-12-16 に A案を選択）。
  行が本来無視したかったファイル名は履歴に無く不明だが、削除してもローカル専用ファイルは未追跡として見えるようになるだけで消えない。

## 変更の概要

- `scripts/validate-copier-update.py` に `inspect_ignored_managed_files` を追加した。
  更新後の所有権目録の `copier_managed` パターンに一致し、Git に無視され（`git ls-files --others --ignored --exclude-standard`）未追跡のままディスクにあるファイルを不合格とし、対象パスと無視規則の出典（`git check-ignore -v`）、直し方（無視規則の修正、または `git add -f` による追跡）をメッセージに含める。
  `template/.project-agent-workflow/scripts/validate-copier-update.py` はその鏡写しで、バイト同一を保った。
- 誤検出対策として、copier.yml の `_exclude` と同じ `__pycache__` / `*.pyc` を除外した。
  プロジェクト所有（seeded）側は対象外とし、配布先ごとの例外リストは作らなかった。
- `template/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md` の Non-Destructive Update Contract に、新しい不合格条件を明記した。
- `tests/test-copier-migration.py` の `CopierOwnedContentValidationTest` に5ケースを追加した（無視された管理対象ファイルの不合格と出典表示、追跡済みなら合格、管理対象外の無視ファイルは合格、`__pycache__` の無視は合格、seeded の無視は合格）。
- `copier.yml` と `ownership.yaml` には触れていない。
  したがって検証器内の目録ハッシュの更新も不要である。
- 「目録の固定パスがディスクにも Git にも無い」検出は入れなかった。
  条件付き出荷（`ci_autofix_mode` 無効時の workflow 等）との切り分けが要るため、Issue #131 の棚卸し領域として見送った。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.test-copier-migration.CopierOwnedContentValidationTest`（追加5ケースを含む13件）
  - `python3 -m unittest tests.test-copier-migration`（ファイル全体、32件）
  - `python3 tests/test-verify-copier-update.py`（85件）
  - `python3 scripts/check-copier-template.py`
  - `git diff --check`、`python3 -m py_compile`（変更した Python ファイル）
  - 並行プルリクエスト #150（Issue #146）との変更ファイルの重なり確認
- 結果:
  - `test-copier-migration` は対象クラス13件・ファイル全体32件とも合格した。
  - `check-copier-template` は合格した（根本と鏡写しのバイト同一を含む）。
    新規複製直後はファイルモードの環境現象で1度落ちたが、索引どおりのモードへ戻すと合格した（リポジトリの既知の扱い）。
  - 並行プルリクエスト #150 の変更5ファイルと、この変更のファイルは重なっていない。
  - `test-verify-copier-update` は85件中1件が失敗した。
    失敗は `test_external_clean_filter_is_blocked_without_execution` で、変更前の状態（ベースライン）でも同じテストが同じ形（期待する終了コード2に対して0）で失敗することを、対象テストだけの再実行で確認した。
    このため、この変更による失敗ではなく、この VM の環境に由来する既存の失敗として扱い、全体の判定は CI に委ねる。
- 行っていない検証と、その理由: 全体スイートはローカルで実行していない。
  リポジトリの検証方針（対象を絞ったローカル確認と、全体は PR の CI）に従った。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: Copier 更新後の検証だけである。
  配布先が新しい版へ更新する最初の更新から、この検出が効く。
  段階2の実測では、配布先3件とも無視され未追跡の管理対象ファイルは0件だった。
- 戻す方法: このプルリクエストのマージコミットを revert する。

## 残件

- 段階4: gakumasu-timeline への取り込みプルリクエスト（`.gitignore` 33行目の削除と、v1.7.0 テンプレートとバイト同一の `.github/pull_request_template.md` の追加）。
  別担当が並行実施する。
- Issue #134 の完了判定は、段階3と段階4の両方がそろってから行う。
